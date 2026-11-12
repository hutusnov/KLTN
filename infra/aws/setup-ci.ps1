param([string]$AwsCli = 'aws', [string]$Profile = 'netpolguard-team')
$ErrorActionPreference = 'Stop'
$region = 'ap-southeast-2'
$project = '121378765151'
function Read-Aws([string[]]$CommandArgs) {
    $value = & $AwsCli @CommandArgs --profile $Profile --region $region --output json --no-cli-pager
    if ($LASTEXITCODE -ne 0) { throw 'AWS command failed' }
    if ($value) { return ($value | ConvertFrom-Json) }
}
function Write-Aws([string[]]$CommandArgs) {
    $identity = Read-Aws @('sts', 'get-caller-identity')
    if ($identity.Account -ne $project) { throw 'Unexpected AWS project' }
    Read-Aws $CommandArgs
}
$identity = Read-Aws @('sts', 'get-caller-identity')
if ($identity.Account -ne $project) { throw 'Unexpected AWS project' }
$roleName = 'NetPolGuardCiInstanceRole'
$profileName = 'NetPolGuardCiInstanceProfile'
$roles = Read-Aws @('iam', 'list-roles')
if ($roleName -notin $roles.Roles.RoleName) {
    $trust = @{Version='2012-10-17'; Statement=@(@{Effect='Allow'; Principal=@{Service='ec2.amazonaws.com'}; Action='sts:AssumeRole'})}
    $trustPath = Join-Path $PSScriptRoot 'instance-trust.json'
    $trust | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 $trustPath
    Write-Aws @('iam', 'create-role', '--role-name', $roleName, '--assume-role-policy-document', ('file://' + $trustPath)) | Out-Null
}
Write-Aws @('iam', 'attach-role-policy', '--role-name', $roleName, '--policy-arn', 'arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore') | Out-Null
$profiles = Read-Aws @('iam', 'list-instance-profiles')
if ($profileName -notin $profiles.InstanceProfiles.InstanceProfileName) {
    Write-Aws @('iam', 'create-instance-profile', '--instance-profile-name', $profileName) | Out-Null
}
$instanceProfile = Read-Aws @('iam', 'get-instance-profile', '--instance-profile-name', $profileName)
if ($roleName -notin $instanceProfile.InstanceProfile.Roles.RoleName) {
    Write-Aws @('iam', 'add-role-to-instance-profile', '--instance-profile-name', $profileName, '--role-name', $roleName) | Out-Null
}
$groups = Read-Aws @('ec2', 'describe-security-groups', '--filters', 'Name=group-name,Values=netpolguard-ci', 'Name=vpc-id,Values=vpc-01294b81225a3a852')
if ($groups.SecurityGroups.Count -eq 0) {
    $group = Write-Aws @('ec2', 'create-security-group', '--group-name', 'netpolguard-ci', '--description', 'NetPolGuard temporary CI lab - no inbound access', '--vpc-id', 'vpc-01294b81225a3a852')
    $sgId = $group.GroupId
} else {
    $sgId = $groups.SecurityGroups[0].GroupId
    if ($groups.SecurityGroups[0].IpPermissions.Count -gt 0) { throw 'Existing CI group permits inbound traffic; review required' }
}
$config = @{image='ami-01e91e94accc42eec'; subnet='subnet-0fbb36ee1e7cc3207'; securityGroup=$sgId}
$config | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $PSScriptRoot 'ci-config.json')
Write-Output "CI prerequisites ready: $sgId. Generate and attach ci-policy.json separately."
