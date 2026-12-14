from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


WORKFLOW = Path(__file__).resolve().parents[1] / 'workflows' / 'issue-reconciliation.md'


def load_collector():
    source = WORKFLOW.read_text().split("python3 - <<'PY'\n", 1)[1].split('\n      evidence =', 1)[0]
    module = SimpleNamespace()
    exec('\n'.join(line[6:] for line in source.splitlines()), vars(module))
    return module


def issue(number, title, body=''):
    return {'number': number, 'title': title, 'body': body, 'url': f'https://github.com/example/project/issues/{number}'}


class IssueReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.collector = load_collector()

    def test_shortlist_ranks_patch_overlap_and_skips_linked_or_metadata_only_matches(self):
        issues = [issue(1, 'Parser crashes on empty input'), issue(2, 'Fix import benchmark'),
                  issue(3, 'Parser crashes on empty input', 'The parser crashes on empty input'),
                  issue(4, 'Parser crashes on empty input', None)]
        matches = self.collector.shortlist(issues, {3}, {'import', 'benchmark', 'empty'},
                                           {'parser', 'crashes', 'empty', 'input'})
        self.assertEqual([match['number'] for match in matches], [1, 4])

    def test_shortlist_is_bounded_and_stable_for_equal_matches(self):
        issues = [issue(number, 'Empty input', 'x' * 5000) for number in range(1, 13)]
        matches = self.collector.shortlist(issues, set(), {'empty'}, {'empty', 'input'})
        self.assertEqual([match['number'] for match in matches], list(range(1, 11)))
        self.assertEqual(len(matches[0]['body']), 4000)

    def test_detects_changed_revision_before_using_github_evidence(self):
        pr = {'number': 9, 'state': 'open', 'head': {'sha': 'old'}, 'base': {'sha': 'b', 'ref': 'main'},
              'title': 'Fix parser', 'body': None, 'draft': False}
        self.collector.gh = Mock(return_value={**pr, 'head': {'sha': 'new'}})
        self.assertEqual(self.collector.collect({'pull_request': pr}, 'example/project'), {'stale': True})
        self.collector.gh.assert_called_once_with('api', 'repos/example/project/pulls/9')

    def test_collects_patches_and_preserves_same_number_from_another_repository(self):
        pr = {'number': 9, 'state': 'open', 'head': {'sha': 'a'}, 'base': {'sha': 'b', 'ref': 'main'},
              'title': 'Handle empty input', 'body': None, 'draft': False, 'changed_files': 1}
        context = {'data': {'repository': {'pullRequest': {
            'closingIssuesReferences': {'nodes': [{'number': 4, 'repository': {'nameWithOwner': 'elsewhere/project'}}]},
            'comments': {'nodes': [{'author': {'login': 'contributor'}, 'body': '### Issue reconciliation'},
                                   {'author': {'login': 'github-actions'}, 'body': '### Issue reconciliation\nPrevious result'}]},
        }}}}
        patches = [{'filename': 'parser.py', 'patch': '@@ -1 +1 @@\n+return empty_input'}]
        checks = [{'name': 'Unit tests', 'status': 'completed', 'conclusion': 'success'}]
        self.collector.gh = Mock(side_effect=[pr, context, patches, [issue(4, 'Empty input')], checks, pr])
        evidence = self.collector.collect({'pull_request': pr, 'repository': {'default_branch': 'main'}}, 'example/project')
        self.assertEqual([candidate['number'] for candidate in evidence['issues']], [4])
        self.assertEqual(evidence['files'][0]['patch'], patches[0]['patch'])
        self.assertEqual(evidence['checks'], checks)
        self.assertTrue(evidence['previous_advisory'].endswith('Previous result'))


if __name__ == '__main__':
    unittest.main()
