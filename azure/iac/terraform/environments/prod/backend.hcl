# Remote state in an Azure Storage account; create it once before the first 	erraform init.
resource_group_name  = "ekko-tfstate-rg"
storage_account_name = "ekkotfstate"
container_name       = "tfstate"
key                  = "ekko-prod.tfstate"
use_azuread_auth     = true
