output "cluster_name" {
  description = "Name of the created EKS cluster"
  value       = module.eks.cluster_name
}

output "cluster_endpoint" {
  description = "Kubernetes API endpoint"
  value       = module.eks.cluster_endpoint
}

output "ecr_repository_urls" {
  description = "URLs of the ECR repositories for use in Jenkins"
  value       = { for k, repo in aws_ecr_repository.app_repos : k => repo.repository_url }
}

output "configure_kubectl" {
  description = "Command to connect the local kubectl to the new EKS cluster"
  value       = "aws eks update-kubeconfig --region ${var.aws_region} --name ${module.eks.cluster_name}"
}