mock_provider "openstack" {}

variables {
  lab = {
    name      = "npg-test"
    subnet    = "10.82.10.0/24"
    dns       = ["192.0.2.53"]
    admin_ip  = "192.0.2.10"
    router_id = "test-router"
    key_pair  = "test-key"
    image_id  = "test-image"
  }
}

run "cluster" {
  command = plan
  assert {
    condition     = length(openstack_compute_instance_v2.node) == 4 && length(output.inventory.workers.hosts) == 3 && output.inventory.control.hosts.node-control.ansible_host == "10.82.10.10"
    error_message = "Expected only four cluster nodes"
  }
  assert {
    condition     = alltrue([for k, v in openstack_compute_instance_v2.node : v.flavor_name == (k == "control" ? "m1.large" : "m1.xlarge") && one(v.block_device).volume_size == 100 && one(v.block_device).destination_type == "volume"])
    error_message = "Unexpected flavor or boot disk"
  }
  assert {
    condition     = openstack_networking_secgroup_rule_v2.ssh.remote_ip_prefix == "192.0.2.10/32" && openstack_networking_secgroup_rule_v2.ssh.port_range_min == 22 && openstack_networking_secgroup_rule_v2.ssh.port_range_max == 22
    error_message = "Admin must be one SSH source"
  }
}

run "with_helpers" {
  command = plan
  variables {
    lab = merge(var.lab, { ci = true, inference_disk_gb = 72 })
  }
  override_resource {
    override_during = plan
    target          = openstack_networking_secgroup_v2.lab["cluster"]
    values          = { id = "cluster-test" }
  }
  override_resource {
    override_during = plan
    target          = openstack_networking_secgroup_v2.lab["admin"]
    values          = { id = "admin-test" }
  }
  assert {
    condition     = length(local.nodes) == 6 && local.nodes.inference.disk == 72 && local.nodes.ci.disk == 100 && length(distinct([for n in local.nodes : n.host])) == 6
    error_message = "Unexpected sizing"
  }
  assert {
    condition     = alltrue([for k, v in openstack_networking_port_v2.node : contains(v.security_group_ids, "cluster-test") == (!contains(["ci", "inference"], k))])
    error_message = "Cluster ports must exclude helpers"
  }
}

run "deny_public_subnet" {
  command = plan
  variables { lab = merge(var.lab, { subnet = "203.0.113.0/24" }) }
  expect_failures = [var.lab]
}

run "deny_wide_ssh" {
  command = plan
  variables { lab = merge(var.lab, { admin_ip = "0.0.0.0/0" }) }
  expect_failures = [var.lab]
}
