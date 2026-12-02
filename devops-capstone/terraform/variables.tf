variable "cluster_name" {
  type    = string
  default = "devops-capstone"
}

variable "grafana_admin_password" {
  type      = string
  sensitive = true
  default   = "admin-change-me"
}
