.PHONY: install lint test demo portal verify report policy-test tf-validate
install: ; pip install -r requirements.txt
lint:    ; python -m engine.cli lint
test:    ; python -m pytest -q
demo:    ; python -m engine.cli demo
portal:  ; python portal/server.py 8080
verify:  ; python -m engine.cli verify
report:  ; python -m engine.cli report
policy-test: ; opa test policy/rego -v
tf-validate: ; cd aws/terraform && terraform init -backend=false && terraform validate && cd ../../gcp/modules/secure-bucket && terraform init -backend=false && terraform validate
