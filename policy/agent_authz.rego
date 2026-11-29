package agent.authz

import rego.v1

# Models the platform team has approved for agent use.
approved_models := {"claude", "gpt", "llama-local"}

default allow := false

allow if {
	input.model in approved_models
	not pii_leaves_region
}

# Data residency: PII may only go to a model hosted in the same region as the data.
pii_leaves_region if {
	input.data_class == "PII"
	input.model_region != input.data_region
}

reasons contains "model not approved" if not input.model in approved_models

reasons contains "PII would leave its data region" if pii_leaves_region
