import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import aws_ci_lab as lab


class AwsCiLabTests(unittest.TestCase):
    def test_diagnostic_batch_uses_validated_parameters_and_existing_deadline(self):
        env = {'NPG_BATCH_APP': 'online-boutique', 'NPG_BATCH_STRATEGY': 'change-aware', 'NPG_BATCH_INDEX': '2'}
        with patch.dict(lab.os.environ, env), patch.object(lab, 'send', return_value='command') as send, \
                patch.object(lab, 'wait_command', return_value={'Status': 'Success'}) as wait:
            lab.execute_lab('i-test', 'rq-batch')
            self.assertIn('scripts/run_extended_batch.py', send.call_args.args[1])
            self.assertIn('--execute --application online-boutique --strategy change-aware --batch 2', send.call_args.args[1])
            self.assertEqual(send.call_args.args[2], 2100)
            wait.assert_called_once_with('i-test', 'command', 2190)

    def test_invalid_batch_or_pr_metadata_refused_before_provision(self):
        valid = {'NPG_BATCH_APP': 'teastore', 'NPG_BATCH_STRATEGY': 'full-matrix', 'NPG_BATCH_INDEX': '1'}
        for env, metadata in ((dict(valid, NPG_BATCH_INDEX='1; echo invalid'), None), (valid, 'pr.json')):
            with tempfile.TemporaryDirectory() as temp, patch.dict(lab.os.environ, env), patch.object(lab, 'provision') as provision:
                output = Path(temp) / 'new'
                with self.assertRaises(ValueError):
                    lab.run_lab(output, '123-1', suite='rq-batch', pr_metadata=metadata)
                provision.assert_not_called()
                self.assertFalse(output.exists())

    def test_provision_retains_persistent_stop_for_both_runtime_budgets(self):
        import base64
        for extended, minutes in ((False, 90), (True, 120)):
            with self.subTest(extended=extended), tempfile.TemporaryDirectory() as directory:
                with patch.object(lab, 'instances', return_value=[]), patch.object(
                        lab, 'aws', return_value={'Instances': [{'InstanceId': 'i-test'}]}) as aws:
                    lab.provision(Path(directory), '123-1', extended_remediation=extended)
                request = aws.call_args.args[2]
                script = base64.b64decode(request['UserData']).decode()
                self.assertIn("'+%s minutes'" % minutes, script)
                self.assertIn('Persistent=true', script)
                self.assertIn('systemctl enable --now netpolguard-stop.timer', script)
                self.assertEqual(request['InstanceInitiatedShutdownBehavior'], 'stop')
                self.assertTrue(request['BlockDeviceMappings'][0]['Ebs']['DeleteOnTermination'])

    def test_recovery_only_starts_owned_lab_and_exports(self):
        instance = {'InstanceId': 'i-retained', 'State': {'Name': 'stopped'},
                    'Tags': [{'Key': k, 'Value': v} for k, v in {**lab.TAGS, 'Run': '123-1'}.items()]}
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(lab, 'instances', side_effect=[[instance], [{**instance, 'State': {'Name': 'running'}}]]), \
             patch.object(lab, 'aws', side_effect=[{}, {'InstanceInformationList': [{'PingStatus': 'Online'}]}]) as aws, \
             patch.object(lab, 'remote', return_value='scheduled') as remote, \
             patch.object(lab, 'collect') as collect:
            out = Path(tmp) / 'new'
            self.assertEqual(lab.recover_lab(out, '123-1'), 0)
            aws.assert_any_call('ec2', 'start-instances', {'InstanceIds': ['i-retained']}, mutate=True)
            collect.assert_called_once_with('i-retained', out)
            self.assertIn('shutdown -h +60', remote.call_args.args[1])
        with patch.object(lab, 'instances', return_value=[dict(instance, Tags=[])]), patch.object(lab, 'aws') as aws:
            with self.assertRaises(RuntimeError):
                lab.recover_lab(Path('unused'), '123-1')
            aws.assert_not_called()

    def test_recovery_retries_instance_shutdown_only_once(self):
        instance = {'InstanceId': 'i-retained', 'State': {'Name': 'stopped'},
                    'StateReason': {'Code': 'Client.InstanceInitiatedShutdown'},
                    'Tags': [{'Key': k, 'Value': v} for k, v in {**lab.TAGS, 'Run': '123-1'}.items()]}
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(lab, 'instances', return_value=[instance]), patch.object(lab, 'aws') as aws:
                with patch.object(lab.time, 'sleep'), patch.object(lab, 'collect') as collect:
                    with self.assertRaisesRegex(RuntimeError, 'refusing repeated'):
                        lab.recover_lab(Path(tmp) / 'new', '123-1')
                    self.assertEqual(aws.call_count, 2)
                    collect.assert_not_called()

    def test_recovery_does_not_restart_unexplained_stop(self):
        instance = {'InstanceId': 'i-retained', 'State': {'Name': 'running'},
                    'Tags': [{'Key': k, 'Value': v} for k, v in {**lab.TAGS, 'Run': '123-1'}.items()]}
        stopped = {**instance, 'State': {'Name': 'stopped'}}
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(lab, 'instances', side_effect=[[instance], [stopped]]), patch.object(lab, 'aws') as aws:
                with self.assertRaisesRegex(RuntimeError, 'unexplained'):
                    lab.recover_lab(Path(tmp) / 'new', '123-1')
                aws.assert_not_called()

    def test_multiport_suite_uses_separate_runner_and_evidence(self):
        with patch.object(lab, 'send', return_value='command') as send, \
             patch.object(lab, 'wait_command', return_value={'Status': 'Success'}):
            lab.execute_lab('i-test', 'remediation-multiport')
            command = send.call_args.args[1]
            self.assertIn('scripts/run_multiport_lab.py', command)
            self.assertIn('--output /opt/netpolguard-lab/runtime/remediation-multiport', command)
            self.assertNotIn('--proposals', command)
            send.assert_called_once()

    def test_unknown_suite_never_sends_command(self):
        with patch.object(lab, 'send') as send:
            with self.assertRaises(ValueError):
                lab.execute_lab('i-test', 'unknown')
            send.assert_not_called()

    def test_teastore_remediation_cases_use_isolated_evidence_and_bounded_execution(self):
        for suite, case in [('teastore-remediation-under', 'peer-mismatch'),
                            ('teastore-remediation-over', 'extra-peer')]:
            with self.subTest(suite=suite), patch.object(lab, 'send', return_value='command') as send, \
                 patch.object(lab, 'wait_command', return_value={'Status': 'Success'}) as wait:
                lab.execute_lab('i-test', suite)
                command = send.call_args.args[1]
                self.assertIn('scripts/run_teastore_remediation.py', command)
                self.assertIn('--output /opt/netpolguard-lab/runtime/' + suite, command)
                self.assertIn('--bundle benchmarks/applications/teastore/generated --case ' + case, command)
                self.assertNotIn('--proposals', command)
                self.assertNotIn('--model', command)
                self.assertEqual(send.call_args.args[2], 5100)
                send.assert_called_once()
                wait.assert_called_once_with('i-test', 'command', 5190)

    def test_remediation_suite_runs_once_with_bounded_deadline(self):
        with patch.object(lab, 'send', return_value='command') as send, \
             patch.object(lab, 'wait_command', return_value={'Status': 'Success'}) as wait:
            lab.execute_lab('i-test', 'remediation')
            command = send.call_args.args[1]
            self.assertIn('scripts/run_remediation_lab.py', command)
            self.assertNotIn('scripts/run_s2_lab.py', command)
            self.assertEqual(send.call_args.args[2], 2100)
            wait.assert_called_once_with('i-test', 'command', 2190)

    def test_launch_is_bounded_and_has_recovery_tags(self):
        request = lab.launch_request({'image': 'ami-test', 'subnet': 'subnet-test', 'securityGroup': 'sg-test'},
                                     '123-1', '#!/bin/bash\ntrue')
        self.assertEqual((request['MinCount'], request['MaxCount']), (1, 1))
        self.assertEqual(request['InstanceInitiatedShutdownBehavior'], 'stop')
        self.assertTrue(request['BlockDeviceMappings'][0]['Ebs']['Encrypted'])
        self.assertEqual(request['MetadataOptions']['HttpTokens'], 'required')
        self.assertEqual(len(request['TagSpecifications']), 2)
        with self.assertRaises(ValueError):
            lab.launch_request({}, '../bad', '')

    def test_wrong_project_cannot_mutate(self):
        with patch.object(lab.subprocess, 'run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout = '{"Account":"092787234893"}'
            with self.assertRaises(RuntimeError):
                lab.aws('ec2', 'terminate-instances', {}, mutate=True)
            self.assertEqual(run.call_count, 1)
            self.assertIn('get-caller-identity', run.call_args.args[0])

    def test_refuse_existing_lab_before_launch(self):
        with patch.object(lab, 'instances', return_value=[{'InstanceId': 'i-existing'}]), \
             patch.object(lab, 'aws') as aws:
            with tempfile.TemporaryDirectory() as directory, self.assertRaises(RuntimeError):
                lab.provision(Path(directory), '123-1')
            aws.assert_not_called()

    def test_no_artifact_means_stop_even_with_local_export(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            (out / 'export-verified.json').write_text('{}')
            instance = {'InstanceId': 'i-lab', 'State': {'Name': 'running'},
                        'Tags': [{'Key': k, 'Value': v} for k, v in {**lab.TAGS, 'Run': '123-1'}.items()]}
            stopped = {**instance, 'State': {'Name': 'stopped'}}
            with patch.object(lab, 'instances', side_effect=[[instance], [stopped]]), \
                 patch.object(lab, 'aws') as aws:
                self.assertEqual(lab.cleanup(out, '123-1', ''), 1)
                self.assertEqual(aws.call_args.args[1], 'stop-instances')

    def test_artifact_and_verified_export_allow_termination(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            (out / 'export-verified.json').write_text('{}')
            instance = {'InstanceId': 'i-lab', 'State': {'Name': 'running'},
                        'Tags': [{'Key': k, 'Value': v} for k, v in {**lab.TAGS, 'Run': '123-1'}.items()]}
            terminated = {**instance, 'State': {'Name': 'terminated'}}
            with patch.object(lab, 'instances', side_effect=[[instance], [terminated]]), \
                 patch.object(lab, 'aws') as aws:
                self.assertEqual(lab.cleanup(out, '123-1', '456'), 0)
                self.assertEqual(aws.call_args.args[1], 'terminate-instances')
                self.assertTrue(json.loads((out / 'cleanup.json').read_text())['exported'])

    def test_foreign_instance_is_never_stopped(self):
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(lab, 'instances', return_value=[{'Tags': []}]), \
             patch.object(lab, 'aws') as aws:
            with self.assertRaises(RuntimeError):
                lab.cleanup(Path(directory), '123-1', '456')
            aws.assert_not_called()
