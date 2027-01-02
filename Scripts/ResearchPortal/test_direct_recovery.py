"""Reconcile the Windows browser transcripts with both Linux queues and Fig5 inputs."""
from hashlib import sha256
import json
import unittest
from uuid import UUID

from network_inspect import check, project_id
from test_network_selection import DOC, PROJECT, VARIANTS, fingerprint
from test_network_shared import variant_bytes


class DirectRecovery(unittest.TestCase):
    def test_independent_queues(self):
        data = json.loads((DOC / 'DirectRecovery.json').read_text('utf8'))
        build = json.loads((DOC / 'CandidateBuild.json').read_text('utf8'))
        service = build['direct']['L11-L12']['info']['serve']
        self.assertEqual(service['version'], '0.0.0.23')
        self.assertEqual(data['clientPlatform'], 'Windows')
        self.assertEqual(data['hosts'], {'first': 'L11', 'second': 'L12'})
        self.assertFalse(data['releaseAuthorized'])
        self.assertFalse(data['cleanSystem'])
        self.assertEqual(set(data['reports']), {'chromium', 'firefox'})
        runs, receipts, stores, commands = set(), set(), set(), set()
        for browser, trial in data['reports'].items():
            self.assertEqual(trial['browser'], browser)
            self.assertEqual(trial['revision'], 'fa7496d05be21d047a89c327babe185080ee470b')
            self.assertEqual(trial['offline'], 'server_unavailable')
            self.assertEqual(trial['linux'], {k: service[k] for k in ('project', 'binaries')})
            self.assertEqual(trial['client'], data['reports']['chromium']['client'])
            for value in trial['client'].values():
                fingerprint(value)
            self.assertEqual(len(trial['recovery']), 2)
            preserved = trial['preserved']
            self.assertEqual(set(preserved), {'started', 'worker.lock', 'inputs.json', 'request.json', 'submission.json'})
            for key, value in preserved.items():
                fingerprint(value)
                if key.endswith('.json'):
                    self.assertEqual(value, trial['first']['files'][key])
            for i, (name, server, machine, reference) in enumerate((
                    ('first', 'win', '31', 'two'), ('second', 'other', '32', 'three'))):
                run, event = trial[name], trial['recovery'][i]
                row, profile = run['row'], run['profile']
                check(profile, server, service['binaries']['console'], project_id(PROJECT), '151', machine)
                self.assertEqual(profile['platform'], 'Linux')
                stores.add(profile['workspaceId'])
                runs.add(row['id'])
                receipts.add(row['receiptSha256'])
                self.assertEqual(row['receiptSha256'], run['files']['receipt.json'])
                self.assertEqual((row['state'], row['ticks'], row['ns'], row['owner']),
                                 ('completed', 3200, 2 + i, '151'))
                inputs = {'snapshot/' + k: sha256(v).hexdigest() for k, v in variant_bytes(2 + i).items()}
                self.assertEqual({k: v for k, v in run['files'].items() if k.startswith('snapshot/')}, inputs)
                self.assertEqual(event['id'], row['id'])
                self.assertEqual(event['owner'], row['owner'])
                self.assertEqual(event['explicitRetries'], i)
                self.assertEqual(event['dropped'], ('response', 'request')[i])
                self.assertEqual(event['lookupStatus'], (200, 409)[i])
                link = dict(server=server, binding=profile['binding'])
                start, following = run['actions']
                self.assertEqual(start, dict(action='projectStart', **link, command=event['command'],
                                             ns=2 + i, paused=i == 0, parentOwner='', parentRun='',
                                             parentReceiptSha256=''))
                raw = json.dumps(start, separators=(',', ':')).encode()
                self.assertEqual(sha256(raw).hexdigest(), event['bodySha256'])
                self.assertEqual(run['lookups'], [dict(action='projectLookup', **link, command=start['command'])])
                if i == 0:
                    self.assertEqual(following, dict(action='projectResume', **link, owner='151',
                                                     id=row['id'], command=following['command']))
                else:
                    self.assertEqual(following, start)
                commands.update(UUID(cmd['command']) for cmd in run['actions'])
                replay = run['calculation']
                self.assertEqual(replay, data['reports']['chromium'][name]['calculation'])
                self.assertEqual((replay['rows'], replay['columns']), (3200, 9))
                self.assertEqual(replay['trace'], VARIANTS[reference])
                self.assertEqual(replay['errors'], [0] * 9)
                self.assertEqual(replay['maxError'], 0)
                self.assertTrue(replay['unchanged'])
        self.assertEqual((len(runs), len(receipts), len(stores), len(commands)), (4, 4, 4, 6))
