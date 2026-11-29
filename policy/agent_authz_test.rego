package agent.authz_test

import rego.v1

import data.agent.authz

test_allow_same_region if {
	authz.allow with input as {"model": "claude", "data_class": "PII", "data_region": "us", "model_region": "us"}
}

test_deny_pii_cross_region if {
	not authz.allow with input as {"model": "claude", "data_class": "PII", "data_region": "eu", "model_region": "us"}
}

test_deny_unapproved_model if {
	not authz.allow with input as {"model": "random-llm", "data_class": "public", "data_region": "us", "model_region": "us"}
}
