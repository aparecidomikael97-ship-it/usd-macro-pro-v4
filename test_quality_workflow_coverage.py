import re
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parent
WORKFLOW=ROOT/".github"/"workflows"/"quality-tests.yml"

class QualityWorkflowCoverageTests(unittest.TestCase):
    def test_every_root_test_file_is_executed_by_quality_workflow(self):
        text=WORKFLOW.read_text(encoding="utf-8")
        listed=set(re.findall(r"(?m)^\s+(test_[A-Za-z0-9_]+\.py)\s*\\?$",text))
        discovered={p.name for p in ROOT.glob("test_*.py")}
        missing=sorted(discovered-listed)
        self.assertEqual(missing,[],f"Quality workflow omits test files: {missing}")


    def test_workflow_yaml_files_are_not_collapsed_into_literal_newline_text(self):
        workflow_dir=ROOT/".github"/"workflows"
        malformed=[]
        for path in sorted(workflow_dir.glob("*.yml")):
            raw=path.read_text(encoding="utf-8")
            physical_lines=len(raw.splitlines())
            literal_newlines=raw.count("\\n")
            if physical_lines <= 2 and literal_newlines >= 3:
                malformed.append(
                    f"{path.name}: physical_lines={physical_lines}, literal_newlines={literal_newlines}"
                )
        self.assertEqual(
            malformed,
            [],
            "Workflow YAML appears serialized as one line with literal \\n markers: "
            + "; ".join(malformed),
        )


    def test_core_workflows_use_current_node24_action_generation(self):
        workflow_dir=ROOT/".github"/"workflows"
        names=("quality-tests.yml","autopilot-v107.yml","atlasquant-checkpoint.yml","coleta_automatica.yml","atlasquant-integration-gate.yml","atlasquant-source-parity.yml","atlasquant-ui-smoke.yml","production-build-identity.yml")
        joined="\n".join((workflow_dir/name).read_text(encoding="utf-8") for name in names)
        self.assertNotIn("actions/checkout@v4",joined)
        self.assertNotIn("actions/setup-python@v5",joined)
        self.assertNotIn("actions/upload-artifact@v4",joined)
        self.assertIn("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",joined)
        self.assertIn("actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97",joined)
        self.assertIn("actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a",joined)


    def test_production_observability_workflows_are_read_only_and_candidate_safe(self):
        workflow_dir=ROOT/".github"/"workflows"
        health=(workflow_dir/"production-health.yml").read_text(encoding="utf-8")
        browser=(workflow_dir/"production-browser-smoke.yml").read_text(encoding="utf-8")
        for name,src in (("production-health.yml",health),("production-browser-smoke.yml",browser)):
            with self.subTest(name=name):
                self.assertIn("permissions:\n  contents: read",src)
                self.assertNotIn("contents: write",src)
                self.assertNotIn("GITHUB_TOKEN_HISTORICO",src)
                self.assertNotIn("requests.put(",src)
        self.assertIn("branches: [main]",health)
        trigger=browser.split("permissions:",1)[0]
        self.assertIn("workflow_dispatch:",trigger)
        self.assertNotIn("\n  push:",trigger)
        self.assertIn("schedule:",trigger)
        self.assertNotIn("workflow_run:",trigger)
        self.assertIn("actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97",browser)
        self.assertIn("actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a",browser)
        self.assertIn("Warm production service",browser)
        self.assertIn("$APP_URL/_stcore/health",browser)
        self.assertIn("for attempt in range(1, 6)",browser)
        self.assertIn("for render_attempt in range(1, 7)",browser)
        self.assertIn('page.on("console"',browser)
        self.assertIn('page.on("pageerror"',browser)
        self.assertIn('"http_attempts": http_attempts',browser)
        self.assertIn('"http_status_history": status_history',browser)
        self.assertIn("reload_response = page.reload",browser)
        self.assertIn("status = reload_response.status",browser)
        self.assertIn('"render_attempts": render_attempts',browser)
        self.assertIn('"page_errors": page_errors[-10:]',browser)
        self.assertIn('"horizontal_overflow_px": horizontal_overflow',browser)
        self.assertIn('document.documentElement.scrollWidth',browser)
        self.assertIn('if horizontal_overflow > 8:',browser)
        self.assertIn('page.reload(wait_until="domcontentloaded"',browser)
        self.assertIn("stMainBlockContainer",browser)
        self.assertIn("stTextInput",browser)
        self.assertIn('"AtlasQuant" in page_title',browser)
        self.assertIn('"AtlasQuant" in body_text',browser)
        self.assertIn("if not rendered:",browser)
        self.assertNotIn("body vazio/curto",browser)


    def test_production_build_identity_is_read_only_and_exact_source_based(self):
        src=(ROOT/".github"/"workflows"/"production-build-identity.yml").read_text(encoding="utf-8")
        trigger=src.split("permissions:",1)[0]
        self.assertIn("workflow_dispatch:",trigger)
        self.assertNotIn("\n  push:",trigger)
        self.assertNotIn("branches: [main]",trigger)
        self.assertNotIn("schedule:",trigger)
        self.assertIn("permissions:\n  contents: read",src)
        self.assertNotIn("contents: write",src)
        self.assertNotIn("GITHUB_TOKEN_HISTORICO",src)
        self.assertNotIn("secrets.",src)
        self.assertIn("short_source_fingerprint",src)
        self.assertIn("#atlasquant-source-build-marker",src)
        self.assertIn("AQBUILD:",src)
        self.assertIn("source_build==expected",src)
        self.assertIn("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",src)
        self.assertIn("actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97",src)
        self.assertIn("actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a",src)

    def test_quality_push_paths_cover_render_deploy_reconciliation(self):
        src=WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('"deploy/**"',src)
        self.assertIn('".github/workflows/render-deploy-control.yml"',src)
        self.assertIn('".github/workflows/production-build-identity.yml"',src)
        self.assertIn('".github/workflows/production-browser-smoke.yml"',src)

    def test_integration_ui_smoke_is_local_read_only_and_mobile_aware(self):
        src=(ROOT/".github"/"workflows"/"atlasquant-ui-smoke.yml").read_text(encoding="utf-8")
        self.assertIn("atlasquant-integration",src)
        self.assertIn("atlasquant-release-final",src)
        self.assertIn("permissions:\n  contents: read",src)
        self.assertNotIn("contents: write",src)
        self.assertIn('ATLASQUANT_ENV: "LOCAL"',src)
        self.assertIn('ATLASQUANT_AUTH_REQUIRED: "false"',src)
        self.assertIn('ATLASQUANT_OFFLINE_SMOKE: "true"',src)
        self.assertIn('page.locator(".aq-hero").count()',src)
        self.assertIn('"ATLASQUANT" in body_text',src)
        self.assertIn('"Carregando dados macroeconômicos globais" in body_text',src)
        self.assertIn('"hero_count":hero_count',src)
        self.assertIn('"loading_macro":loading_macro',src)
        self.assertIn('"width":390',src)
        self.assertIn('"width":1440',src)
        self.assertIn("horizontal_overflow_px",src)
        self.assertIn("stException",src)
        self.assertIn("actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a",src)
        self.assertNotIn("secrets.",src)



    def test_integration_gate_is_source_only_manual_and_current_main_based(self):
        src=(ROOT/".github"/"workflows"/"atlasquant-integration-gate.yml").read_text(encoding="utf-8")
        self.assertIn("branches: [atlasquant-integration]",src)
        self.assertIn("fetch-depth: 0",src)
        self.assertIn("git fetch origin main --prune",src)
        self.assertIn("merge-base",src)
        self.assertIn("origin/main...HEAD",src)
        self.assertIn("evaluate_integration_candidate",src)
        self.assertIn("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",src)
        self.assertIn("actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97",src)
        self.assertIn("actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a",src)
        self.assertNotIn("contents: write",src)
        self.assertNotIn("git merge",src)
        self.assertNotIn("git push",src)



    def test_runtime_source_parity_workflow_is_read_only_and_integration_based(self):
        src=(ROOT/".github"/"workflows"/"atlasquant-source-parity.yml").read_text(encoding="utf-8")
        self.assertIn("branches: [atlasquant-runtime, atlasquant-integration]",src)
        self.assertIn("permissions:\n  contents: read",src)
        self.assertIn("git fetch origin atlasquant-integration atlasquant-runtime --prune",src)
        self.assertIn('branch=="atlasquant-integration"',src)
        self.assertIn('branch=="atlasquant-runtime"',src)
        self.assertIn("compare_source_trees",src)
        self.assertIn("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",src)
        self.assertIn("actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97",src)
        self.assertIn("actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a",src)
        self.assertNotIn("contents: write",src)
        self.assertNotIn("git push",src)
        self.assertNotIn("update-ref",src)




class AionLibraryMainGatePreflightTests(unittest.TestCase):
    """Regression tests for the read-only proposed-workflow gate.

    These fixtures prove the verifier detects missing/unsafe configurations.
    They do NOT claim the current workflow already supports main-PR E2E.
    """

    @staticmethod
    def _sample():
        from scripts.aion_library_ci_gate_preflight import EXPECTED_FLAGS, EXPECTED_PATHS
        lines = [
            "name: Synthetic browser+PG only",
            "on:",
            "  workflow_dispatch:",
            "  pull_request:",
            "    branches:",
            "      - main",
            "      - review/aion-library-joint-reconciliation-v1-20261001",
            "    paths:",
        ]
        lines.extend("      - '" + path + "'" for path in sorted(EXPECTED_PATHS))
        lines.extend([
            "permissions:",
            "  contents: read",
            "jobs:",
            "  actual-app-browser-pg-synthetic:",
            "    env:",
        ])
        lines.extend("      " + key + ": '" + value + "'" for key, value in EXPECTED_FLAGS.items())
        lines.extend([
            "    services:",
            "      postgres:",
            "        image: postgres:16",
            "    steps:",
            "      - run: echo localhost:5432/aion_library_sandbox",
            "      - run: python scripts/test_aion_library_browser_pg_joint.py",
            "      - run: python -m unittest test_atlasquant_aion_library_server_selection_pg",
        ])
        return "\n".join(lines) + "\n"

    def test_read_only_gate_accepts_exact_scoped_synthetic_fixture(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        self.assertEqual(inspect_workflow(self._sample()), [])

    def test_gate_denies_missing_main_trigger(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        altered = self._sample().replace("      - main\n", "")
        self.assertTrue(any("missing main" in error for error in inspect_workflow(altered)))

    def test_gate_denies_missing_authorization_path(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        altered = self._sample().replace("      - 'aion_core/library_*.py'\n", "")
        self.assertTrue(any("missing exact path" in error for error in inspect_workflow(altered)))

    def test_gate_denies_production_environment(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        altered = self._sample().replace("ATLASQUANT_ENV: 'SANDBOX'",
                                         "ATLASQUANT_ENV: 'PRODUCTION'")
        self.assertTrue(any("ATLASQUANT_ENV" in error for error in inspect_workflow(altered)))

    def test_gate_denies_remote_pg_dsn_even_if_localhost_mentioned_elsewhere(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        local = "postgresql://library_sandbox:synthetic_ci_only_not_for_production@localhost:5432/aion_library_sandbox"
        altered = self._sample().replace(local, "postgresql://nonlocal-host.example/production")
        # The run marker still mentions localhost, so validate JOB env specifically.
        self.assertTrue(any("AION_LIB_TEST_PG_DSN" in e for e in inspect_workflow(altered)))

    def test_gate_denies_non_postgresql_service_image(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        altered = self._sample().replace("image: postgres:16", "image: redis:7")
        self.assertTrue(any("PostgreSQL service" in e for e in inspect_workflow(altered)))

    def test_gate_denies_write_permissions(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        altered = self._sample().replace("contents: read", "contents: write")
        errors = inspect_workflow(altered)
        self.assertTrue(any("write permissions" in error for error in errors))

    def test_gate_denies_unbounded_paths_and_new_push_events(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        altered = self._sample().replace("    paths:", "    paths:\n      - '**/*'")
        altered = altered.replace("  pull_request:", "  push:\n  pull_request:")
        errors = inspect_workflow(altered)
        self.assertTrue(any("unbounded path" in error for error in errors))
        self.assertTrue(any("only workflow_dispatch" in error for error in errors))

    def test_gate_denies_comment_only_main(self):
        from scripts.aion_library_ci_gate_preflight import inspect_workflow
        altered = self._sample().replace("      - main\n", "      # - main\n")
        self.assertTrue(any("missing main" in error for error in inspect_workflow(altered)))



if __name__=="__main__":
    unittest.main()
