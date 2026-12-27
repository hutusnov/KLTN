variable "lab" {
  type = object({
    name              = string
    subnet            = string
    dns               = list(string)
    admin_ip          = string
    router_id         = string
    image_id          = string
    key_pair          = string
    ci                = optional(bool, false)
    inference_disk_gb = optional(number, 0)
  })
  validation {
    condition = (
      can(regex("^[a-z][a-z0-9-]{1,30}$", var.lab.name)) &&
      alltrue([for id in [var.lab.router_id, var.lab.image_id, var.lab.key_pair] : length(trimspace(id)) > 0]) &&
      length(var.lab.dns) > 0 && alltrue([for ip in concat(var.lab.dns, [var.lab.admin_ip]) : can(cidrnetmask("${ip}/32"))]) &&
      can(regex("^(10[.]|172[.](1[6-9]|2[0-9]|3[01])[.]|192[.]168[.]).*[.]0/24$", var.lab.subnet)) &&
      can(cidrnetmask(var.lab.subnet)) &&
      var.lab.inference_disk_gb >= 0 && floor(var.lab.inference_disk_gb) == var.lab.inference_disk_gb
    )
    error_message = "Supply a private IPv4 /24 network, DNS, one admin IPv4 host, resource identifiers and a whole disk size."
  }
}

locals {
  nodes = merge(
    { control = { group = "control", host = 10, flavor = "m1.large", disk = 100 } },
    { for i in range(1, 4) : "worker-${i}" => { group = "workers", host = 10 + i, flavor = "m1.xlarge", disk = 100 } },
    var.lab.ci ? { ci = { group = "ci", host = 20, flavor = "m1.large", disk = 100 } } : {},
    var.lab.inference_disk_gb > 0 ? { inference = { group = "inference", host = 21, flavor = "m1.xlarge", disk = var.lab.inference_disk_gb } } : {}
  )
}

resource "openstack_networking_network_v2" "lab" {
  name   = var.lab.name
  shared = false
}

resource "openstack_networking_subnet_v2" "lab" {
  name            = var.lab.name
  network_id      = openstack_networking_network_v2.lab.id
  cidr            = var.lab.subnet
  ip_version      = 4
  dns_nameservers = var.lab.dns
  enable_dhcp     = true
}

resource "openstack_networking_router_interface_v2" "lab" {
  router_id = var.lab.router_id
  subnet_id = openstack_networking_subnet_v2.lab.id
}

resource "openstack_networking_secgroup_v2" "lab" {
  for_each = toset(["admin", "cluster"])
  name     = "${var.lab.name}-${each.key}"
}

resource "openstack_networking_secgroup_rule_v2" "ssh" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 22
  port_range_max    = 22
  remote_ip_prefix  = "${var.lab.admin_ip}/32"
  security_group_id = openstack_networking_secgroup_v2.lab["admin"].id
}

resource "openstack_networking_secgroup_rule_v2" "internal" {
  direction         = "ingress"
  ethertype         = "IPv4"
  remote_group_id   = openstack_networking_secgroup_v2.lab["cluster"].id
  security_group_id = openstack_networking_secgroup_v2.lab["cluster"].id
}

resource "openstack_networking_port_v2" "node" {
  for_each   = local.nodes
  name       = "${var.lab.name}-${each.key}"
  network_id = openstack_networking_network_v2.lab.id
  security_group_ids = concat([openstack_networking_secgroup_v2.lab["admin"].id],
  contains(["control", "workers"], each.value.group) ? [openstack_networking_secgroup_v2.lab["cluster"].id] : [])
  fixed_ip {
    subnet_id  = openstack_networking_subnet_v2.lab.id
    ip_address = cidrhost(var.lab.subnet, each.value.host)
  }
}

resource "openstack_compute_instance_v2" "node" {
  for_each    = local.nodes
  depends_on  = [openstack_networking_router_interface_v2.lab]
  name        = "${var.lab.name}-${each.key}"
  flavor_name = each.value.flavor
  key_pair    = var.lab.key_pair
  network {
    port = openstack_networking_port_v2.node[each.key].id
  }
  block_device {
    uuid                  = var.lab.image_id
    source_type           = "image"
    destination_type      = "volume"
    volume_size           = each.value.disk
    boot_index            = 0
    delete_on_termination = true
  }
}

output "inventory" {
  value = { for group in distinct([for n in local.nodes : n.group]) : group => {
    hosts = { for k, n in local.nodes : "node-${k}" => { ansible_host = cidrhost(var.lab.subnet, n.host) } if n.group == group }
  } }
  depends_on = [openstack_compute_instance_v2.node]
}
