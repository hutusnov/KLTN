"""Render scoped CI policy from the fixed lab configuration; no AWS mutations."""
import json
from pathlib import Path


def build(config):
    prefix = 'arn:aws:ec2:ap-southeast-2:121378765151:'
    tag_conditions = {'aws:RequestTag/Project': 'NetPolGuard', 'aws:RequestTag/Environment': 'github-ci'}
    def allow(sid, actions, resources, condition=None):
        value = dict(Sid=sid, Effect='Allow', Action=actions, Resource=resources)
        if condition:
            value['Condition'] = condition
        return value
    return {'Version': '2012-10-17', 'Statement': [
        allow('LaunchNetworkAndImage', 'ec2:RunInstances', [
            'arn:aws:ec2:ap-southeast-2::image/' + config['image'],
            prefix + 'subnet/' + config['subnet'], prefix + 'security-group/' + config['securityGroup'],
            prefix + 'network-interface/*']),
        allow('LaunchSmallTaggedInstance', 'ec2:RunInstances', prefix + 'instance/*', {
            'StringEquals': {**tag_conditions, 'ec2:InstanceType': 'm7i-flex.large',
                             'ec2:MetadataHttpTokens': 'required'},
            'Null': {'aws:RequestTag/Run': 'false'}}),
        allow('LaunchSmallEncryptedVolume', 'ec2:RunInstances', prefix + 'volume/*', {
            'StringEquals': {**tag_conditions, 'ec2:VolumeType': 'gp3'},
            'Bool': {'ec2:Encrypted': 'true'}, 'NumericLessThanEquals': {'ec2:VolumeSize': '30'},
            'Null': {'aws:RequestTag/Run': 'false'}}),
        allow('TagOnlyAtLaunch', 'ec2:CreateTags', [prefix + 'instance/*', prefix + 'volume/*'],
              {'StringEquals': {'ec2:CreateAction': 'RunInstances'}}),
        allow('ManageOnlyCiLab', ['ec2:StopInstances', 'ec2:TerminateInstances'], prefix + 'instance/*',
              {'StringEquals': {'ec2:ResourceTag/Project': 'NetPolGuard',
                                'ec2:ResourceTag/Environment': 'github-ci'}}),
        allow('ReadLabState', ['ec2:DescribeInstances', 'ec2:DescribeVolumes',
                              'ssm:DescribeInstanceInformation', 'ssm:GetCommandInvocation'], '*',
              {'StringEquals': {'aws:RequestedRegion': 'ap-southeast-2'}}),
        allow('ShellDocument', 'ssm:SendCommand', 'arn:aws:ssm:ap-southeast-2::document/AWS-RunShellScript'),
        allow('CommandsOnlyOnCiLab', 'ssm:SendCommand', prefix + 'instance/*',
              {'StringEquals': {'ssm:resourceTag/Project': 'NetPolGuard',
                                'ssm:resourceTag/Environment': 'github-ci'}}),
        allow('PassOnlyLabRole', 'iam:PassRole', 'arn:aws:iam::121378765151:role/NetPolGuardCiInstanceRole',
              {'StringEquals': {'iam:PassedToService': 'ec2.amazonaws.com'}}),
    ]}


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / 'infra/aws/ci-config.json').read_text())
    (root / 'infra/aws/ci-policy.json').write_text(json.dumps(build(config), indent=2) + '\n')
