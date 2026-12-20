# Graph Report - way2australia  (2026-12-20)

## Corpus Check
- 469 files · ~694,046 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 49 file(s) not represented in the graph (top: .jsonl 25, (none) 21, .mdc 1)

## Summary
- 8724 nodes · 27360 edges · 316 communities (236 shown, 80 thin omitted)
- Extraction: 74% EXTRACTED · 26% INFERRED · 0% AMBIGUOUS · INFERRED: 7018 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `dab7a2a5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_compare.py
- test_anthropic_api.py
- test_fallback.py
- DenseIndex
- test_validate.py
- RetrievalConfigurationError
- test_applicability.py
- test_index.py
- test_time_bound.py
- Factory
- classify_reranker_error
- load_retrieval_config
- test_retrieval_eval.py
- compare.py
- open_retrieval
- test_suite_v2.py
- LockedEmbedder
- AnswerService
- QdrantIndexStore
- test_retriever.py
- 007 — Hybrid Retrieval Requirements
- test_validate_knowledge.py
- AccessContext
- BGE-M3 Adapter
- day1_baseline.yaml
- Spec 002 document model and repository
- GeneratorUnavailableError
- test_suite_v3.py
- index_factory
- Evaluation CLI Tests
- Factory
- typing
- ModelGuard
- RetrievalAuthorizationError
- test_lexical_standalone.py
- 009 — Chunking Experiments Requirements
- Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)
- KnowledgeDocument
- ingestion/test_service.py
- test_lexical_cli.py
- Spec 006 evaluation framework
- Settings
- Workflow Reviewer
- LocalDocumentRepository
- FallbackRetriever
- LexicalIndex
- 014 — Retrieval Time Bound Requirements
- Ingestion (Phase 1 baseline, Spec 004)
- Stable command surface (target interface; implemented targets listed)
- re
- HeadingChunker
- retrieval_eval.py
- test_generation_eval.py
- ingestion/errors.py
- ingestion/errors.py
- DECISIONS.md architecture decision log
- FakeTokenizer
- MonkeyPatch
- ingestion.yaml
- Evaluation Phase 1 framework (Spec 006)
- rendered_prompt
- ChunkerIdentity
- Requirements traceability
- EvaluationConfigurationError
- IngestionConfigurationError
- make eval-retrieval
- evaluation/validate.py
- test_manifest_validation.py
- with
- embedder
- Phase 1 RAG query pipeline
- LexicalIndexBindingError
- asyncio
- generation_eval.py
- Evaluation Suite (public-eval-v1)
- test_rerank_eval.py
- test_baseline.py
- embedder
- repositories/__init__.py
- pytest
- test_verify_budget_hook.py
- retrieval.yaml
- FallbackReason
- test_status_handling.py
- RerankSkipReason
- rerank
- Backend stack
- embedder
- roles
- AWS target
- test_keepwarm.py
- Roadmap 10 - Grounded generation + citations
- Repository Structure
- test_cli_unchanged.py
- AnswerHandling
- Round 1 — 2026-11-04
- Phase 2 - Knowledge Operations
- CURRENT_STATE.md current state document
- healthcheck
- Constitution
- ensure_live_qdrant
- TestControls
- test_serving_startup.py
- Task-gated agent workflow loop
- SpyIndex
- Engineering Conventions
- prompt_switch.py
- Development Workflow
- FakeEmbedder
- baseline_cli.py
- Mock assessments, scoring, feedback and review windows
- 012 — Grounded Generation Requirements
- AGENTS.md Project Rules
- generation.yaml
- test_repository_contract.py
- Roadmap 7 - Chunking experiments
- test_strategy_eval.py
- build_production
- load_retrieval_config
- check_hit (fail-closed re-check)
- Knowledge Schema and Metadata
- .answer
- 015 — Prompt v2 Requirements
- QdrantIndexStore
- Baseline runner and result JSON
- 006 Evaluation Framework Tasks
- NAATI CCL booking, fees, cancellation, results and credential validity
- eval-security
- precedence
- Phase 1 - Production-oriented RAG
- NAATI CCL candidate rules and test-day setup
- sys
- EligibilityPolicy / GUEST_PUBLIC_POLICY
- Product Context
- ResolvedAccess
- verify_budget.py
- DroppedClauseLexical
- NAATI CCL test format, scoring and results
- PromptRegistry
- Roadmap 10 - Grounded generation + citations
- Evaluation Package (evaluation/)
- eval-retrieval
- Retrieval fallback (Spec 008, D056-D062)
- Phase 0 - Project bootstrap
- Vocabulary, flashcards and free access
- make retrieve
- Evaluation Framework Goal
- Versioning and Releases
- test_cli_config.py
- pathlib
- Spec 004 retrospective round 1 (PASS)
- eval-compare
- Payments, account access and support boundaries
- Home Affairs credentialled community language points
- DenseRetriever
- Spec 012 — task reviews
- test_context.py
- Mission
- Way2Australia public offering and assistant scope
- Materials and dialogue practice
- json
- policy
- policy
- policy
- policy
- Phase 2 Analytics Event Contract
- Frontend stack
- StackHolder
- test_graphify_guard.py
- Canonical document metadata
- Orchestrator State Machine
- Project Context README
- Developer tooling
- R13 Unchanged behavior and protected paths
- Retrospective verdict PASS
- way2australia-rag
- Phase 1 analytics event contract
- Spec-driven development workflow
- D025 persona_scope informational
- T9 deviation: git_dirty true in BM25 and hybrid result files
- way2australia
- test_answer_route.py
- way2australia-observability
- write
- security_eval.py
- 016 — CI/CD Requirements
- _RealStubReranker
- test_content_hash.py
- test_stack.py
- make retrieve
- FakeGenerator
- policy
- RetrievalConfig
- LoadedSuite
- test_opening_lifecycle.py
- counting
- 013 — HTTP Route and Serving Policy Requirements
- test_goldens.py
- make index-lexical
- test_eligibility.py
- Spec 005 dense retrieval baseline
- Spec 005 dense retrieval baseline
- marker_report
- D050 SQLite FTS5 lexical store, not Qdrant sparse vectors (Spec 007)
- test_prompt_switch.py
- generation_poisoned_evidence
- Readiness
- test_concurrency.py
- test_serving_config.py
- test_suite_v5.py
- graphify_guard.py
- T6 — suite v4 (round 1, stage 4)
- lifespan.py
- MonkeyPatch
- versions
- 016 — CI/CD Design
- test_bound_path_refuses_lexical_v1_under_lexical_v2
- Spec 002 document model and repository
- hybrid
- Round 1 — 2026-11-13
- LockedReranker
- TestModelFreeCheck
- 015 — Prompt v2 Tasks
- test_ask_cli.py
- Target repository shape (apps, packages, knowledge, sources, evaluation, tests, config, experiments, analytics, prompts, docs, infra)
- test_route_hides_forbidden_documents_on_every_serving_path
- serving.yaml
- tokenizer.py
- Round 1 — 2026-12-10
- 007 — Hybrid Retrieval Tasks
- os
- security_index.py
- DocumentRepository Protocol (async)
- FilterDroppingIndex
- Round 1 — 2026-11-03
- Round 1 — 2026-11-04
- Round 1 — 2026-12-07
- retrieval_identity
- generators
- Round 1 — 2026-12-14
- 013 — Task Reviews
- FallbackRetriever
- 016 — CI/CD Tasks
- Eligible failures: Qdrant connect/network, Qdrant timeout, model load/download failure with network __cause__
- T6 — preparation (round 1)
- test_transcript_metrics.py
- Authorization enforced before generation
- T6 — model choice, default config and v4 candidates (round 1, stage 3)
- canonical_json
- reranked_run
- make_payload
- T6 — Security gate over the fallback paths
- Way2Australia AI Platform Master Implementation Plan
- test_hybrid_closes_retrieval_when_answer_errors
- GatedReranker
- Roadmap 3 - Ingestion baseline
- lexical_closes
- bge_tokenizer_fixture
- test_prompt_version_zero_is_refused_by_the_parser
- 014 — Retrieval Time Bound Design
- stalled_port
- 016 — CI/CD Task Reviews
- counting
- counting
- typing

## God Nodes (most connected - your core abstractions)
1. `open_retrieval()` - 144 edges
2. `LocalDocumentRepository` - 129 edges
3. `FakeGenerator` - 116 edges
4. `DenseIndex` - 109 edges
5. `ResolvedAccess` - 107 edges
6. `FallbackRetriever` - 99 edges
7. `AnswerService` - 94 edges
8. `RetrievalConfigurationError` - 94 edges
9. `RetrievalResult` - 92 edges
10. `ResolvedLote` - 88 edges

## Surprising Connections (you probably didn't know these)
- `Acceptance criteria` --references--> `GoldenCase`  [INFERRED]
  .kiro/specs/017-anthropic-default-prompt-v3-suite-v5/requirements.md → packages/rag/src/way2australia_rag/evaluation/models.py
- `Suite v4 contents` --references--> `_promotion_problems()`  [INFERRED]
  .kiro/specs/012-grounded-generation/task-reviews.md → packages/rag/src/way2australia_rag/evaluation/validate.py
- `Acceptance criteria` --references--> `GeneratorInfo`  [INFERRED]
  .kiro/specs/017-anthropic-default-prompt-v3-suite-v5/requirements.md → packages/rag/src/way2australia_rag/generation/base.py
- `Acceptance criteria` --references--> `Generator`  [INFERRED]
  .kiro/specs/012-grounded-generation/requirements.md → packages/rag/src/way2australia_rag/generation/base.py
- `Deviations from the approved plan` --references--> `ClaudeMessagesAdapter`  [INFERRED]
  .kiro/specs/012-grounded-generation/review.md → packages/rag/src/way2australia_rag/generation/claude.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Failure classification to fallback serving flow** — kiro_specs_008_retrieval_fallback_design_classify_qdrant_error, kiro_specs_008_retrieval_fallback_design_classify_model_error, kiro_specs_008_retrieval_fallback_design_retrievalunavailableerror, kiro_specs_008_retrieval_fallback_design_fallbackretriever, kiro_specs_008_retrieval_fallback_design_bm25retriever [EXTRACTED 0.85]
- **Standalone lexical open (identity then freshness, no Qdrant)** — kiro_specs_008_retrieval_fallback_design_indexidentity, kiro_specs_008_retrieval_fallback_design_open_standalone_lexical, kiro_specs_008_retrieval_fallback_design_verify_fresh, kiro_specs_008_retrieval_fallback_design_bm25retriever [EXTRACTED 0.85]
- **Authorization applied inside every retrieval leg before fusion** — docs_project_decisions_d035, docs_project_decisions_d040, kiro_specs_007_hybrid_retrieval_design_bm25_retriever, kiro_specs_007_hybrid_retrieval_design_hybrid_retriever [EXTRACTED 0.95]
- **Default strategy decision: R13 rule, T9 runs, D055** — kiro_specs_007_hybrid_retrieval_requirements_r13_default_strategy_decision, kiro_specs_007_hybrid_retrieval_tasks_t9_comparison_gate, docs_project_decisions_d055 [EXTRACTED 0.95]
- **Spec 008 task sequence T1-T8 delivering R1-R14** — kiro_specs_008_retrieval_fallback_tasks_t1_failure_classification_and_qdrant_timeouts, kiro_specs_008_retrieval_fallback_tasks_t2_index_identity_standalone_lexical_open_and_freshness_check, kiro_specs_008_retrieval_fallback_tasks_t3, kiro_specs_008_retrieval_fallback_tasks_t4_fallback_policy_for_hybrid_and_result_marking, kiro_specs_008_retrieval_fallback_tasks_t5, kiro_specs_008_retrieval_fallback_tasks_t6_security_gate_over_the_fallback_paths, kiro_specs_008_retrieval_fallback_tasks_t7_real_runs_user_owned_gate, kiro_specs_008_retrieval_fallback_tasks_t8_documentation_decisions_and_final_verification [EXTRACTED 0.95]
- **Spec 008 deliverable** — docs_project_current_state_spec008, docs_project_current_state_cap_errors, docs_project_current_state_cap_standalone, docs_project_current_state_cap_fallback, docs_project_current_state_cap_result22, docs_project_current_state_cap_security5 [EXTRACTED 1.00]
- **Authorization enforcement chain** — docs_project_decisions_d006, docs_project_decisions_d035, docs_project_decisions_d040, docs_project_decisions_d045, docs_project_decisions_build_access_filter, docs_project_decisions_check_hit [EXTRACTED 1.00]
- **Retrieval fallback stack** — docs_project_decisions_d057, docs_project_decisions_d058, docs_project_decisions_d059, docs_project_decisions_d060, docs_project_decisions_d061, docs_project_decisions_d062 [EXTRACTED 1.00]
- **Graceful degradation paths** — docs_project_roadmap_dense_to_bm25, docs_project_roadmap_reranker_failure, docs_project_roadmap_qdrant_to_fts5, docs_project_roadmap_model_failure [EXTRACTED 1.00]
- **Intentionally avoided technology choices** — docs_project_tech_stack_langgraph, docs_project_tech_stack_bedrock_knowledge_bases, docs_project_tech_stack_bedrock_agents, docs_project_tech_stack_kubernetes, docs_project_tech_stack_multiple_vector_dbs, docs_project_tech_stack_agent_orchestration, docs_project_tech_stack_fine_tuning, docs_project_tech_stack_microservices, docs_project_tech_stack_heavy_frameworks [EXTRACTED 1.00]
- **Hybrid retrieval pipeline** — docs_project_tech_stack_qdrant, way2australia_ai_platform_implementation_plan_bge_m3, docs_project_tech_stack_sqlite_fts5, docs_project_tech_stack_bm25_fts5, docs_project_tech_stack_rrf [EXTRACTED 1.00]
- **Evaluation make targets sharing the suite loader** — _kiro_specs_006_evaluation_framework_design_validate_evaluation, _kiro_specs_006_evaluation_framework_design_eval_retrieval, _kiro_specs_006_evaluation_framework_design_eval_security, _kiro_specs_006_evaluation_framework_design_eval_compare, _kiro_specs_006_evaluation_framework_design_suite_loader [EXTRACTED 1.00]
- **Guest authorization path (resolve, filter, re-check)** — _kiro_specs_005_dense_retrieval_baseline_design_accesscontext, _kiro_specs_005_dense_retrieval_baseline_design_resolve_access, _kiro_specs_005_dense_retrieval_baseline_design_build_access_filter, _kiro_specs_005_dense_retrieval_baseline_design_check_hit [EXTRACTED 1.00]
- **Ingestion pipeline components** — _kiro_specs_004_ingestion_baseline_design_ingestionservice, _kiro_specs_004_ingestion_baseline_design_headingchunker, _kiro_specs_004_ingestion_baseline_design_embedder_protocol, _kiro_specs_004_ingestion_baseline_design_qdrantindexstore [EXTRACTED 1.00]
- **Authorization hard gate construction** — _kiro_specs_006_evaluation_framework_design_eval_security, _kiro_specs_006_evaluation_framework_design_security_index, _kiro_specs_006_evaluation_framework_design_forbidden_variants, _kiro_specs_006_evaluation_framework_design_one_access_path, _kiro_specs_006_evaluation_framework_design_security_gate [EXTRACTED 1.00]
- **Task-gated spec workflow roles** — agent_skills_spec_planner_skill_spec_planner_skill, agent_skills_spec_implementer_skill_spec_implementer_skill, agent_skills_task_reviewer_skill_task_reviewer_skill, agent_skills_spec_reviewer_skill_spec_reviewer_skill [EXTRACTED 1.00]
- **Task-gated workflow roles** — _kiro_specs_003_task_gated_workflow_design_spec_orchestrator, _kiro_specs_003_task_gated_workflow_design_spec_implementer, _kiro_specs_003_task_gated_workflow_design_task_reviewer, _kiro_specs_003_task_gated_workflow_design_spec_planner, _kiro_specs_003_task_gated_workflow_design_spec_reviewer [EXTRACTED 1.00]
- **Language, access and source authority separation** — docs_knowledge_schema_and_metadata_access_scope, docs_knowledge_schema_and_metadata_lote_languages, docs_knowledge_schema_and_metadata_authorization_vs_language_independence, docs_knowledge_source_of_truth_source_precedence [INFERRED 0.75]
- **Knowledge Release composition** — way2australia_ai_platform_implementation_plan_knowledge_release, way2australia_ai_platform_implementation_plan_evaluation_suite, way2australia_ai_platform_implementation_plan_release_manifest, way2australia_ai_platform_implementation_plan_document_manifest [INFERRED 0.75]
- **Security regression controls** — way2australia_ai_platform_implementation_plan_staff_only_canary, way2australia_ai_platform_implementation_plan_poisoned_public_document, way2australia_ai_platform_implementation_plan_graceful_degradation, way2australia_ai_platform_implementation_plan_authorization_before_generation [INFERRED 0.75]
- **Retrieval fallback mechanism** — docs_project_architecture_fallback_retriever, docs_project_architecture_unavailable_error, docs_project_architecture_open_retrieval, docs_project_architecture_open_standalone_lexical [INFERRED 0.85]
- **Hybrid retrieval pipeline** — docs_project_architecture_hybrid_retriever, docs_project_architecture_bm25_retriever, docs_project_architecture_dense_retriever, docs_project_architecture_rrf_fuse [INFERRED 0.85]
- **Evaluation command suite** — docs_project_commands_validate_eval, docs_project_commands_eval_retrieval, docs_project_commands_eval_security, docs_project_commands_eval_compare [INFERRED 0.85]
- **Hybrid retrieval pipeline (dense, BM25, RRF, reranker)** — way2australia_ai_platform_implementation_plan_bge_m3, way2australia_ai_platform_implementation_plan_hybrid_rrf, way2australia_ai_platform_implementation_plan_reranker, way2australia_ai_platform_implementation_plan_qdrant [INFERRED 0.85]
- **Lexical stack: tokenizer, FTS5 store and index-lexical command** — kiro_specs_007_hybrid_retrieval_design_lexical_v1_tokenizer, kiro_specs_007_hybrid_retrieval_design_sqlite_fts5_lexical_store [INFERRED 0.85]
- **Task-gated spec workflow** — docs_project_decisions_d023, docs_project_decisions_d031, docs_project_workflow_task_gated_loop, docs_project_workflow_retrospective [INFERRED 0.85]

## Communities (316 total, 80 thin omitted)

### Community 0 - "test_compare.py"
Cohesion: 0.12
Nodes (56): case(), doc(), doc21(), doc22(), ranked(), refusal(), run(), run_cross() (+48 more)

### Community 1 - "test_anthropic_api.py"
Cohesion: 0.05
Nodes (47): Implementation, Review, T5b — round 2, User decision, AnthropicGenerator, FakeCapRunner, uncapped_runner(), _BlockingStub (+39 more)

### Community 2 - "test_fallback.py"
Cohesion: 0.12
Nodes (26): access(), client_at(), closed_port(), Fallback, open_hybrid(), Primary, run_cli(), stalled_port() (+18 more)

### Community 3 - "DenseIndex"
Cohesion: 0.10
Nodes (33): LexicalRow, DenseIndex, build(), dense_fixture(), DroppedClauseIndex, guest(), pub(), retriever() (+25 more)

### Community 4 - "test_validate.py"
Cohesion: 0.09
Nodes (48): manifest(), rows(), test_candidate_decisions_and_promotions(), test_v3_dataset_files_match_their_committed_hashes(), test_v3_manifest_differs_from_v4_lineage_only_in_status(), test_v3_rows_equal_their_v4_copy_except_suite_id(), test_v4_is_replaced_by_the_current_default_suite(), test_v4_manifest_counts_and_lineage() (+40 more)

### Community 5 - "RetrievalConfigurationError"
Cohesion: 0.06
Nodes (49): Implementation detail by spec (as merged), Implementation, 011 — Multilingual Reranking Design, Alternatives / deferred decisions, As-built notes, Components / boundaries, Data flow, Error and failure behavior (+41 more)

### Community 6 - "test_applicability.py"
Cohesion: 0.12
Nodes (35): Implementation, Implementation, Dependencies, active_lote_codes(), _active_list(), resolve_lote(), _DenseLike, IndexIdentity (+27 more)

### Community 7 - "test_index.py"
Cohesion: 0.14
Nodes (41): IndexBindingError, bound_index(), client(), failing_client(), fake_info(), http_client(), make_settings(), open_index() (+33 more)

### Community 8 - "test_time_bound.py"
Cohesion: 0.06
Nodes (34): indexed_client(), wait_for(), _forbidden_is_nearest(), _SharedClient, _answer_logs(), _assert_no_cap_fallbacks(), _Clock, _document_ids() (+26 more)

### Community 9 - "Factory"
Cohesion: 0.05
Nodes (63): Implementation, Implementation, Review, Spec 011 — task reviews, T5 — round 1, T6 — round 1, User decision (2026-11-06), User decision (2026-11-06) (+55 more)

### Community 10 - "classify_reranker_error"
Cohesion: 0.04
Nodes (39): SleepyReranker, Implementation, Review, T1 — round 1, T1 — Reranker contract, adapters, errors and config, Verification, prefer(), RerankerInfo (+31 more)

### Community 11 - "load_retrieval_config"
Cohesion: 0.04
Nodes (72): fake_lexical(), As-built notes, Cross-index comparison (R8), Security gate (R9), Cross-task consistency, Deviations from the approved plan, Findings, Implementation (+64 more)

### Community 12 - "test_retrieval_eval.py"
Cohesion: 0.07
Nodes (48): deterministic_clock(), equivalence_suite(), test_a_reranker_without_the_flag_or_depth_is_refused(), test_reranking_off_has_null_identity_and_no_rerank_unanswerable_keys(), test_unanswerable_rerank_distributions_are_informational(), basic_suite(), build(), default_eval_extras() (+40 more)

### Community 13 - "compare.py"
Cohesion: 0.09
Nodes (43): Implementation, Review, T7 — round 1, User decision, Cross-task consistency, _changed(), _chunker_text(), compare() (+35 more)

### Community 14 - "open_retrieval"
Cohesion: 0.04
Nodes (54): Closed by Spec 013 (moved 2026-11-27, T9), Closed by Spec 017 (moved 2026-12-20, T8), Current goal as of 2026-11-07 (before the split), Former "Not yet implemented" entry (done), History, Next-step log (done items, as of 2026-11-07), One-off: user-owned pre-merge check for Spec 004 (done 2026-10-17), Spec 002 decisions made before approval (+46 more)

### Community 15 - "test_suite_v2.py"
Cohesion: 0.12
Nodes (33): Implementation, Review, T3 — round 1, User decision, base_reference(), edit_jsonl(), lines(), manifest() (+25 more)

### Community 16 - "LockedEmbedder"
Cohesion: 0.08
Nodes (29): build_log_record(), rerank_label(), Data flow, Implementation, Implementation, Review, Smoke check record (user-run, real stack, `anthropic` / `claude-sonnet-5-5`), T6 — round 1 (+21 more)

### Community 17 - "AnswerService"
Cohesion: 0.04
Nodes (74): 012 — Grounded Generation Design, Alternatives / deferred decisions, Data flow, Interfaces / models, `make ask`, `make eval-generation`, Observability, Package / file placement (+66 more)

### Community 18 - "QdrantIndexStore"
Cohesion: 0.08
Nodes (33): IndexSettings, IndexedDocument, IndexPoint, QdrantIndexStore, test_collection_with_1_0_settings_still_binds(), CountingStore, client(), _keyword_indexed() (+25 more)

### Community 19 - "test_retriever.py"
Cohesion: 0.11
Nodes (25): client_with_forbidden(), test_forbidden_points_are_never_returned(), test_store_dropping_the_filter_fails_closed(), test_formula_shows_the_cap_when_k_reaches_document_count(), build_client(), docs(), guest(), make_point() (+17 more)

### Community 20 - "007 — Hybrid Retrieval Requirements"
Cohesion: 0.04
Nodes (46): D049 Suite public-eval-v2 and the closed v1 reference (Spec 007), suite public-eval-v2, BM25Retriever with SQL access clause, eval-compare identity rules (R10), HybridRetriever (dense leg then BM25 leg, no single-leg fallback), lexical-v1 tokenizer (NFC, ZWJ/ZWNJ dropped, L/N/Mn/Mc token chars, 64-term cap), Result format 2.1 and security result 1.1, config/retrieval.yaml and build_retriever strategy factory (+38 more)

### Community 21 - "test_validate_knowledge.py"
Cohesion: 0.21
Nodes (27): load(), test_bad_date_fails_loading_naming_document_and_field(), test_guest_policy_agrees_with_access_policy_config(), test_seed_corpus_still_loads(), test_valid_date_loads(), build_repo(), metadata(), problems_for() (+19 more)

### Community 22 - "AccessContext"
Cohesion: 0.07
Nodes (28): Acceptance criteria, R9 — Unchanged behaviour and protected paths, AccessContext, Role, test_blank_tenant_refused(), test_empty_tenant_refused(), test_no_language_or_scope_fields(), test_roles_match_policy_file() (+20 more)

### Community 23 - "BGE-M3 Adapter"
Cohesion: 0.06
Nodes (18): Model Preferences, Agent Skills README, Implementation Checklist, Spec Implementer Skill, task-reviews.md Implementation Block, Design Template, Change Log, Requirements Template (+10 more)

### Community 24 - "day1_baseline.yaml"
Cohesion: 0.05
Nodes (33): Day-1 Usage, document_manifest.jsonl, golden_public.jsonl, Source-of-Truth Policy, chunking, overlap_tokens, strategy, target_tokens (+25 more)

### Community 25 - "Spec 002 document model and repository"
Cohesion: 0.16
Nodes (15): Pydantic document models and enums, EligibilityPolicy for guest/public, LocalDocumentRepository with manifest schema validation, make validate-knowledge, Spec 002 decisions made before approval (content_hash, fixtures, validate-knowledge), Seed data status: 13 public docs, evaluation datasets, security fixtures, Spec 002 retrospective findings F1-F6, Spec 002 document model and repository (+7 more)

### Community 26 - "GeneratorUnavailableError"
Cohesion: 0.04
Nodes (51): _generator_abandoned(), As-built notes, Bedrock adapter, Components / boundaries, Implementation, Review, T5b — round 1, T3 — Generator interface, fake, Bedrock adapter and config (+43 more)

### Community 27 - "test_suite_v3.py"
Cohesion: 0.11
Nodes (29): Implementation, Review, T1 — round 1, User decision, candidate_row(), candidates(), edit_jsonl(), errors() (+21 more)

### Community 28 - "index_factory"
Cohesion: 0.18
Nodes (18): load_production_ingestion_config(), clean_env(), index_factory(), real_factory(), run(), test_bad_top_k_exits_2(), test_cli_has_no_embedder_or_allow_fake_flag(), test_existing_output_exits_2_before_qdrant() (+10 more)

### Community 29 - "Evaluation CLI Tests"
Cohesion: 0.06
Nodes (45): analyse(), category(), command_kinds(), executed_parts(), executed_text(), expand(), main(), parse_time() (+37 more)

### Community 30 - "Factory"
Cohesion: 0.15
Nodes (16): ask(), Factory, test_a_plain_answer_prints_no_handling_line(), test_a_raised_outcome_prints_numeric_tokens(), test_a_safe_redirect_prints_the_handling_line(), test_an_unknown_prompt_version_exits_two_before_any_work(), test_every_status_exits_zero_and_generator_and_retrieval_close(), build() (+8 more)

### Community 31 - "typing"
Cohesion: 0.07
Nodes (18): _invalid(), post_answer(), get_health(), HealthResponse, error_response(), install_error_handlers(), _internal_handler(), invalid_request() (+10 more)

### Community 33 - "ModelGuard"
Cohesion: 0.08
Nodes (26): `ModelGuard` (`serving/guard.py`), Requirements traceability, Implementation, Review, T3 — round 1, User decision, ModelGuard, worker() (+18 more)

### Community 34 - "RetrievalAuthorizationError"
Cohesion: 0.04
Nodes (60): Acceptance criteria, Acceptance criteria, 010 — Multilingual Retrieval Design, Alternatives / deferred decisions, Applicability builders (R3), As-built notes, Components / boundaries, Continuity command (R10) (+52 more)

### Community 35 - "test_lexical_standalone.py"
Cohesion: 0.16
Nodes (19): build_from(), built(), copy_repository(), expected(), first_document_id(), open_it(), remove_document(), repo_at() (+11 more)

### Community 36 - "009 — Chunking Experiments Requirements"
Cohesion: 0.07
Nodes (28): 009 — Chunking Experiments Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+20 more)

### Community 37 - "Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)"
Cohesion: 0.09
Nodes (36): Baseline runner (refuses fake index without --allow-fake; HitRate@k, Recall@k, MRR, p50/p95, min(1,k/N) random expectation), Binding: embedder model ID, revision, vector size, normalization, fake flag and index_version must equal recorded IndexSettings, BM25Retriever(identity, lexical), BM25 statistics (IDF, avg length) computed over every row of a lexical file, build_access_filter (the only filter builder), build_retriever (only place a strategy name becomes a retriever), retrieval_client_factory (Qdrant client with configured timeouts), config/retrieval.yaml (default_strategy hybrid, RRF k 60, depth 50) (+28 more)

### Community 38 - "KnowledgeDocument"
Cohesion: 0.05
Nodes (12): _check_language_code(), KnowledgeDocument, _document_ids(), collect(), validate_evaluation(), DocumentQuery, DocumentRepository, EligibilityPolicy (+4 more)

### Community 39 - "ingestion/test_service.py"
Cohesion: 0.16
Nodes (25): RunReport, doc(), Harness, test_bumped_document_version_updates(), test_changed_body_updates(), test_changed_metadata_field_updates(), test_chunk_shrink_leaves_no_orphan(), test_chunk_too_long_report_has_no_chunk_text() (+17 more)

### Community 40 - "test_lexical_cli.py"
Cohesion: 0.05
Nodes (56): Implementation, Implementation, Review, Review, T3 — round 2, T3 — round 3, User decision, Implementation (+48 more)

### Community 41 - "Spec 006 evaluation framework"
Cohesion: 0.10
Nodes (29): 006-candidates.jsonl with 7 suggested rows, make eval-compare, make eval-retrieval, make eval-security hard gate, result 2.2 and served-strategy eval-compare, eval-security five paths, governed suite loader and schemas, make validate-evaluation (+21 more)

### Community 42 - "Settings"
Cohesion: 0.11
Nodes (10): get_request_settings(), get_settings(), Settings, isolate_settings_environment(), test_create_app_wires_settings(), test_settings_defaults_without_env_file(), test_settings_load_from_env_file(), test_settings_reject_invalid_port() (+2 more)

### Community 43 - "Workflow Reviewer"
Cohesion: 0.07
Nodes (25): Considered and rejected, Evidence, F1 — <title> [waste | quality risk | process slip] (confidence: high/medium/low), Findings, New features and tools (official sources, since <date>), Not measurable here, P1 — <title> (addresses F#; expected saving: ...), Proposals (+17 more)

### Community 44 - "LocalDocumentRepository"
Cohesion: 0.08
Nodes (63): LocalDocumentRepository, _apply_clean_env(), build(), clean_env(), guest_access(), new_base(), real_queries(), run_gate() (+55 more)

### Community 45 - "FallbackRetriever"
Cohesion: 0.03
Nodes (102): Decisions resolved before drafting, 008 — Retrieval Fallback Design, Alternatives / deferred decisions, Components / boundaries, Data flow, Decisions D056-D062, Design summary, Spec 008 Retrieval Fallback Design (+94 more)

### Community 46 - "LexicalIndex"
Cohesion: 0.06
Nodes (33): As-built notes, Interfaces / models, R3 — Standalone lexical open (`identity.py`, `lexical/store.py`), T2: where the shared pieces live (2026-10-31), Review, T2 — round 1, User decision, User decision (+25 more)

### Community 47 - "014 — Retrieval Time Bound Requirements"
Cohesion: 0.05
Nodes (40): 014 — Retrieval Time Bound Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+32 more)

### Community 48 - "Ingestion (Phase 1 baseline, Spec 004)"
Cohesion: 0.10
Nodes (28): BgeM3Embedder (optional bge-m3 extra, dense only), D025-D030, D032 ingestion decisions, DocumentRepository Protocol (get_document, list_documents), Embedder Protocol, FakeEmbedder (deterministic), GUEST_PUBLIC_POLICY, HeadingChunker (heading v1, character cap, stable section_id slugs), IndexSettings and mismatch comparison (+20 more)

### Community 49 - "Stable command surface (target interface; implemented targets listed)"
Cohesion: 0.09
Nodes (27): optional bge-m3 extra (sentence-transformers, PyTorch), D048 graphify tooling, make experiment CONFIG=... (target; records git commit, release, suite, chunker, embedder, strategy, metrics, latency), make format, Knowledge graph graphify (D048), /graphify . --update (user, once per spec after merge), graphify query / path / explain, graphify update . (+19 more)

### Community 50 - "re"
Cohesion: 0.07
Nodes (15): T7 — Docs, decisions and hand-off, Verification, script_mix(), live_suite_rows(), test_every_v3_query_letter_matches_script_fixture(), test_g062_is_latin_only(), test_non_letters_add_no_script(), test_representative_v3_queries() (+7 more)

### Community 51 - "HeadingChunker"
Cohesion: 0.06
Nodes (59): R3 — Tokenizer `lexical-v1` (`lexical/tokenizer.py`), HeadingChunker, _is_word_char(), slugify(), assert_matches_snapshot(), assert_recursive_chunks_whitespace_fidelity(), assert_structure_chunks_whitespace_fidelity(), chunks_to_records() (+51 more)

### Community 52 - "retrieval_eval.py"
Cohesion: 0.04
Nodes (67): Implementation, Review, T2 — round 1, User decision, Implementation, Review, T5 — round 1, User decision (+59 more)

### Community 53 - "test_generation_eval.py"
Cohesion: 0.05
Nodes (58): Implementation, Review, Review, T5 — round 3, User decision, Implementation, resolve_access(), _config_copy() (+50 more)

### Community 54 - "ingestion/errors.py"
Cohesion: 0.05
Nodes (36): Review, Chunk, EmbedderInfo, IndexSettingsMismatchError, IngestionError, check_chunks(), ChunkTooLongError, _effective_limit() (+28 more)

### Community 55 - "ingestion/errors.py"
Cohesion: 0.09
Nodes (17): Acceptance criteria, R2 — `bge-reranker-v2-m3` adapter and optional extra, BgeM3Embedder, _group_installed(), OptionalDependencyError, missing(), group_installed(), test_constructing_does_not_load_the_model() (+9 more)

### Community 56 - "DECISIONS.md architecture decision log"
Cohesion: 0.06
Nodes (51): HeadingChunker heading v1 2000-char cap, Embedder Protocol, fake and BGE-M3 adapter, IngestionService change detection, make ingest and config/ingestion.yaml, 17-field PointPayload and UUIDv5 point IDs, QdrantIndexStore with companion settings collection, Evaluation Suite includes goldens, refusal, multilingual, security, regression, Finalized stack: Python/FastAPI, Next.js, Qdrant, SQLite FTS5, BGE-M3, Bedrock, Langfuse, CloudWatch, Terraform ap-south-1, GitHub Actions (+43 more)

### Community 57 - "FakeTokenizer"
Cohesion: 0.06
Nodes (52): Implementation, Implementation, Implementation, Implementation, Implementation, Review, Review, Review (+44 more)

### Community 58 - "MonkeyPatch"
Cohesion: 0.11
Nodes (17): build_security_repository(), _fixture_files(), security_repository(), copy_fixtures(), _lexical_work_dir(), spy_lexical_path(), wrapper(), strip_forbidden_terms() (+9 more)

### Community 59 - "ingestion.yaml"
Cohesion: 0.10
Nodes (20): chunker, context_prefix, name, overlap_tokens, target_tokens, version, embedder, batch_size (+12 more)

### Community 60 - "Evaluation Phase 1 framework (Spec 006)"
Cohesion: 0.06
Nodes (37): D042-D047, D053, D054 evaluation decisions, Evaluation assets never written by evaluation code (C6); candidates suggested and human-activated, Ingestion eligibility is the only guard against synthetic/unapproved documents; poisoned_public_document is not an authorization case, Evaluation isolation and gates, models.py, suite.py (tolerant typed cases, read-only load_suite), retrieval_eval.py, slices.py, sections.py, schemas.py, validate.py (referencing registry, validate-evaluation checks), Section-level keys <document_id>#<section_id> (+29 more)

### Community 61 - "rendered_prompt"
Cohesion: 0.05
Nodes (70): Direct Anthropic API generator (2026-11-10 amendment, T5b), Review, classify_error(), UnavailableReason, rendered_prompt(), test_413_is_a_configuration_error_on_bedrock_too(), test_importing_the_module_does_not_import_the_sdk(), APIConnectionError (+62 more)

### Community 62 - "ChunkerIdentity"
Cohesion: 0.06
Nodes (38): 009 — Chunking Experiments Design, Alternatives / deferred decisions, Chunker identity, settings and configuration (R5), Data flow, Design summary, Interfaces / models, Observability, Package / file placement (+30 more)

### Community 63 - "Requirements traceability"
Cohesion: 0.05
Nodes (45): AnswerContract, AnswerRequest, PublicCitation, PublicEvidence, PublicReason, PublicStatus, to_contract(), Slot (+37 more)

### Community 64 - "EvaluationConfigurationError"
Cohesion: 0.05
Nodes (46): R8 — Result format 2.2 (`retrieval_eval.py`), T5 — Evaluation result 2.2 and `eval-compare` by served strategy, Verification, Review, _authority_map(), _compare(), default_security_output_path(), format_summary() (+38 more)

### Community 65 - "IngestionConfigurationError"
Cohesion: 0.08
Nodes (23): Components / boundaries, Error and failure behavior, `recursive` v1 (R4), `structure` v1 (R3), Tokenizer (R1), Truncation guard (R2), T1 — Tokenizer and truncation guard, Verification (+15 more)

### Community 66 - "make eval-retrieval"
Cohesion: 0.12
Nodes (17): --allow-fake (plumbing only, never a recorded baseline), make retrieval-baseline (legacy, frozen Spec 005 producer), BASELINE_ARGS (--embedder, --allow-fake, --top-k, --suite, --release, --output, --config), Baseline metrics HitRate@5, random expectation min(1,5/N), Recall@5, MRR, p50/p95 latency, experiments/results/retrieval-baseline-<index_version>-<UTC>.json, never overwritten, D036 binding rules, D053 result 2.1, eval-retrieval exit 0 or 2 (+9 more)

### Community 67 - "evaluation/validate.py"
Cohesion: 0.11
Nodes (20): Implementation, Review, T1 — round 1, User decision, T3 — Suite v5 data model and validator (`expected_handling`), Verification, EvaluationSchemas, _candidate_rules() (+12 more)

### Community 68 - "test_manifest_validation.py"
Cohesion: 0.27
Nodes (19): load_schema(), metadata(), record(), run(), test_duplicate_document_id_rejected(), test_duplicate_document_version_rejected(), test_frontmatter_errors(), test_frontmatter_missing_required_field() (+11 more)

### Community 69 - "with"
Cohesion: 0.05
Nodes (41): concurrency, cancel-in-progress, group, env, HF_HUB_OFFLINE, TRANSFORMERS_OFFLINE, UV_CACHE_DIR, UV_PYTHON_INSTALL_DIR (+33 more)

### Community 70 - "embedder"
Cohesion: 0.11
Nodes (17): chunker, context_prefix, name, overlap_tokens, target_tokens, version, embedder, batch_size (+9 more)

### Community 71 - "Phase 1 RAG query pipeline"
Cohesion: 0.17
Nodes (13): Deduplication, context budgeting, evidence ordering, Roadmap 9 - Reranking + context building, Reranker failure to hybrid results, Small documents and chunking strategy, Citation strategy (backend-owned validation), FAQ-aware retrieval experiment, Hybrid retrieval (dense + BM25 + RRF), Production knowledge corpus (+5 more)

### Community 72 - "LexicalIndexBindingError"
Cohesion: 0.08
Nodes (42): R4/R5 — Lexical store (`lexical/store.py`, `lexical/build.py`), T3 — `lexical-v1` tokenizer, lexical store and `make index-lexical`, Verification, R4 — Freshness from the repository (`lexical/freshness.py`), Lexical identity and per-document freshness (R6), What happens to existing lexical files (user request), T6 — User-owned real runs and the default index, Verification (+34 more)

### Community 73 - "asyncio"
Cohesion: 0.10
Nodes (33): collect(), _eligible_document_versions(), versions(), list_eligible_documents(), LocalRepositoryConfig, manifest_document_count(), test_every_relevant_document_is_eligible(), test_seed_corpus_is_one_main_chunk_per_document() (+25 more)

### Community 74 - "generation_eval.py"
Cohesion: 0.05
Nodes (73): As-built notes, Generation-side security rows (R6), Cross-task consistency, Deviations from the approved plan, Notes for the next spec, Requirements traceability, 015 — Prompt v2 Task Reviews, Implementation (+65 more)

### Community 75 - "Evaluation Suite (public-eval-v1)"
Cohesion: 0.15
Nodes (12): Atomic publish and rollback, Phase 2 audit trail, Controlled document-change workflow (Release Candidate), Evaluation governance states, Evaluation slices, Evaluation Suite (public-eval-v1), Generation metrics, Evaluation impact detection (+4 more)

### Community 76 - "test_rerank_eval.py"
Cohesion: 0.14
Nodes (26): NotComparableError, doc23(), _FieldSpy, go(), multi_chunk(), test_a_2_4_file_reads_as_not_reranked(), test_a_2_4_reference_compares_with_a_2_5_arm_across_index(), test_a_chunker_difference_is_still_refused_in_every_multi_chunk_pair() (+18 more)

### Community 77 - "test_baseline.py"
Cohesion: 0.09
Nodes (23): case(), clean_env(), cli_run(), DeviceStub, _git(), run(), seeded(), setup() (+15 more)

### Community 78 - "embedder"
Cohesion: 0.14
Nodes (13): chunker, max_chunk_chars, name, version, embedder, batch_size, fake_vector_size, model_id (+5 more)

### Community 79 - "repositories/__init__.py"
Cohesion: 0.05
Nodes (36): DocumentRepositoryError, DocumentValidationError, DuplicateDocumentError, ManifestValidationError, split_frontmatter(), _StringDateLoader, compute_body_sha256(), compute_content_hash() (+28 more)

### Community 80 - "pytest"
Cohesion: 0.08
Nodes (49): D-A smoke-test findings so far (user-run, 2026-11-07; results to follow), Implementation, T3 — round 1, Test changes (T3/T5b null-default assertions changed; each listed), User decision, Implementation, Review, T3 — round 1 (+41 more)

### Community 81 - "test_verify_budget_hook.py"
Cohesion: 0.07
Nodes (7): hook_env(), _load_hook_module(), _run_settings_hook(), TestAgentAndBudget, TestRepoRoot, TestRunsBudgetedMake, TestSettingsHookCommand

### Community 82 - "retrieval.yaml"
Cohesion: 0.07
Nodes (28): default_strategy, fusion, candidate_depth, k, method, weights, lexical, tokenizer (+20 more)

### Community 83 - "FallbackReason"
Cohesion: 0.11
Nodes (28): FallbackReason, Clock, fail(), guest(), _open(), Scripted, SpyBm25, status_error() (+20 more)

### Community 84 - "test_status_handling.py"
Cohesion: 0.57
Nodes (4): golden_count(), suite_with_statuses(), test_exclusions_counted_by_status(), test_suggested_never_returned()

### Community 85 - "RerankSkipReason"
Cohesion: 0.06
Nodes (42): T1: Hugging Face error shapes (confirmed 2026-10-29), T7 — Documentation, decisions, user smoke check and handoff, Verification, RerankSkipReason, classify_model_error(), classify_qdrant_error(), _optional_types(), caused_by() (+34 more)

### Community 86 - "rerank"
Cohesion: 0.09
Nodes (22): default_strategy, fusion, candidate_depth, k, method, weights, lexical, tokenizer (+14 more)

### Community 87 - "Backend stack"
Cohesion: 0.07
Nodes (38): Source documents are truth; chunks, embeddings, sparse entries, Qdrant points and preview indexes are derived artifacts, Full agent orchestration (avoided), Intentionally avoided choices, Backend stack, Bedrock Agents / AgentCore for Phase 1 (avoided), Containers, Custom retrieval metrics (plain Python), DeepEval (not yet a dependency) (+30 more)

### Community 88 - "embedder"
Cohesion: 0.14
Nodes (13): chunker, max_chunk_chars, name, version, embedder, batch_size, fake_vector_size, model_id (+5 more)

### Community 89 - "roles"
Cohesion: 0.12
Nodes (16): allowed_scopes, current_release, default_role, implemented_roles, allowed_scopes, allowed_scopes, roles, admin (+8 more)

### Community 90 - "AWS target"
Cohesion: 0.05
Nodes (42): Roadmap 11 - Observability, Langfuse traces, Stage latency, model/tokens/cost, release/config IDs, AWS target, Bedrock Knowledge Bases as core RAG (avoided), Bedrock model selection criteria, Local multilingual BGE reranker, BM25 via FTS5 bm25() (+34 more)

### Community 91 - "test_keepwarm.py"
Cohesion: 0.07
Nodes (14): open_holder(), test_a_keep_warm_failure_is_logged_by_class_and_readiness_is_unchanged(), embed_query(), __init__(), test_bm25_only_start_skips_the_embed(), test_close_stops_the_keep_warm_then_the_stack_then_the_models(), close(), test_interval_zero_starts_no_thread() (+6 more)

### Community 92 - "Roadmap 10 - Grounded generation + citations"
Cohesion: 0.20
Nodes (12): Answerability and insufficient-evidence response, Docker, Terraform, EC2, ECR, CloudWatch, IAM, Bedrock, Bedrock Runtime (roadmap), Deferred serving concerns (circuit breaker, startup policy, Qdrant 5xx D062), Dense to BM25 degradation, Roadmap 10 - Grounded generation + citations, Roadmap 13 - Graceful degradation, Roadmap 14 - AWS deployment (+4 more)

### Community 93 - "Repository Structure"
Cohesion: 0.25
Nodes (9): apps/api, apps/web, CloudWatch, Future multimodal mock-test evaluation, Langfuse tracing, packages/core, packages/observability, packages/rag (+1 more)

### Community 94 - "test_cli_unchanged.py"
Cohesion: 0.09
Nodes (30): 3. Suite `public-eval-v5` and `expected_handling` (`evaluation/`), Decision, Implementation, Review, Review (round 2), Round 2 — phase A (2026-12-19), Round 2 — phase B (2026-12-19), T4 — round 1 (drafting phase) (+22 more)

### Community 95 - "AnswerHandling"
Cohesion: 0.09
Nodes (34): 015 — Prompt v2 Design, Alternatives / deferred decisions, Data flow, Design summary, Error and failure behavior, Interfaces / models, Observability, Phase 2 compatibility / migration (+26 more)

### Community 96 - "Round 1 — 2026-11-04"
Cohesion: 0.21
Nodes (8): Verification run, Verification run, User decision (2026-11-05), apply_hub_offline_empty_cache(), hub_offline_empty_cache(), _clear_opt_outs(), test_each_opt_out_alone_lifts_the_offline_setup(), test_offline_setup_applied_when_no_opt_out_is_set()

### Community 97 - "Phase 2 - Knowledge Operations"
Cohesion: 0.19
Nodes (14): Admin content management, Agent capabilities only where they solve a real product problem, Audit trail, Basic analytics, Candidate evaluation, Change impact analysis, Evaluation Governance (keep/modify/deprecate/replace), Versioned Evaluation Suite (+6 more)

### Community 98 - "CURRENT_STATE.md current state document"
Cohesion: 0.06
Nodes (58): build_retriever, RetrievalUnavailableError and availability classification, CURRENT_STATE.md current state document, Current goal: Specs 001-008 complete; Spec 008 verified and merged into main (1107b67), plan next spec, Phase 2 Knowledge Release workflow designed not implemented, Public/guest retrieval only in Phase 1; English + Malayalam, Known issue: Qdrant and Hugging Face 5xx not fallback-eligible, Known issue: legacy chillu sequence does not match atomic chillu in BM25 (+50 more)

### Community 99 - "healthcheck"
Cohesion: 0.13
Nodes (14): interval, retries, start_period, test, timeout, container_name, healthcheck, image (+6 more)

### Community 101 - "ensure_live_qdrant"
Cohesion: 0.11
Nodes (13): Cross-task consistency, T1 — Required-Qdrant mode, Verification, qdrant_required(), _client(), _run_pytest(), test_non_one_values_still_skip(), test_required_flag_fails_end_to_end_through_pytest() (+5 more)

### Community 102 - "TestControls"
Cohesion: 0.07
Nodes (17): Requirements traceability, _effective_env(), load_workflow(), _mutated_text(), _problems_after(), _step_named(), _steps(), TestControls (+9 more)

### Community 103 - "test_serving_startup.py"
Cohesion: 0.09
Nodes (33): create_app(), ClientFactory, CountingClient, CountingEmbedder, CountingGenerator, CountingReranker, fake_settings(), stack_factory() (+25 more)

### Community 104 - "Task-gated agent workflow loop"
Cohesion: 0.14
Nodes (12): graphify skill pointer, spec/NNN branch and Spec-Task trailers, spec-implementer skill (one task per run), spec-orchestrator skill, spec-planner skill, spec-reviewer retrospective skill, Task-gated agent workflow loop, task-reviewer skill (read-only) (+4 more)

### Community 105 - "SpyIndex"
Cohesion: 0.18
Nodes (5): OddIdStore, SpyIndex, broken(), test_generation_citation_manipulation_fails_when_validator_is_broken(), broken()

### Community 106 - "Engineering Conventions"
Cohesion: 0.14
Nodes (13): Authorization metadata (access_scope, owner_user_id, tenant_id), Engineering Conventions, IDs and versions conventions, Knowledge files with provenance, Language metadata (content_language, lote_languages), Logging and tracing hygiene, Domain naming terms, Prompts as versioned assets (+5 more)

### Community 107 - "prompt_switch.py"
Cohesion: 0.18
Nodes (15): _block(), _check_lines(), _handling_compliant(), _identity_detail(), _input_refusals(), _is_golden(), _is_romanized_golden(), _is_unanswerable() (+7 more)

### Community 108 - "Development Workflow"
Cohesion: 0.21
Nodes (12): Branching and commits (spec/NNN, Spec-Task trailer), Development Workflow, Multi-agent handoff, Implementation rule: BLOCKED spec issue, Phase discipline, Protected source-of-truth data, Required spec-reviewer retrospective, Agent skills (orchestrator, planner, implementer, task-reviewer, spec-reviewer) (+4 more)

### Community 109 - "FakeEmbedder"
Cohesion: 0.08
Nodes (17): FakeEmbedder, _cosine_to_query(), test_run_retrieval_evaluation_on_multi_chunk_recursive_index(), _text_with_score_below(), __init__(), test_index_settings_1_0_upgrades_in_memory(), test_conforms_to_protocol(), test_declared_vector_size() (+9 more)

### Community 110 - "baseline_cli.py"
Cohesion: 0.08
Nodes (22): Closed known issues and findings (moved 2026-11-07), T2b — User-run probe of prompt v3 on `public-eval-v4` (riskiest-assumption gate), T7 — User-run v1-vs-v3 comparison on `public-eval-v5` (Pair 2, v3-first) and conditional default switch, Verification, Verification, _build_run(), default_output_path(), _mixed() (+14 more)

### Community 111 - "Mock assessments, scoring, feedback and review windows"
Cohesion: 0.15
Nodes (12): Approved packages, pricing and validity, Six approved packages and prices, 60-day package validity, 24-hour cancellation notice, Personal coaching package, 60-minute coaching session on Google Meet, Individual coaching and live appointments, Mock assessments, scoring, feedback and review windows (+4 more)

### Community 112 - "012 — Grounded Generation Requirements"
Cohesion: 0.05
Nodes (41): 012 — Grounded Generation Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+33 more)

### Community 113 - "AGENTS.md Project Rules"
Cohesion: 0.18
Nodes (12): AGENTS.md Project Rules, DocumentRepository Abstraction, Evaluation Governance Rules, Language Separation Rules, Phase 1 Scope, Task-gated Spec Loop, CLAUDE.md Project Instructions, graphify Knowledge Graph Rules (+4 more)

### Community 114 - "generation.yaml"
Cohesion: 0.05
Nodes (40): anthropic, backoff_s, deadline_s, effort, max_tokens, model_id, request_timeout_s, retries (+32 more)

### Community 115 - "test_repository_contract.py"
Cohesion: 0.19
Nodes (12): test_fusion_module_has_no_authorization_or_io_surface(), InMemoryDocumentRepository, make_document(), test_document_query_has_no_filesystem_concepts(), test_document_query_is_immutable(), test_get_document_missing_raises_not_found(), test_get_document_returns_latest_or_requested_version(), test_in_memory_repository_satisfies_protocol() (+4 more)

### Community 116 - "Roadmap 7 - Chunking experiments"
Cohesion: 0.20
Nodes (12): English, Malayalam and mixed queries, FAQ-aware retrieval/indexing, Roadmap 7 - Chunking experiments, Roadmap 8 - Multilingual retrieval, Language applicability handling, Parent-heading context and order-independent section_ids, Recursive chunking baseline, Optional semantic chunking (+4 more)

### Community 117 - "test_strategy_eval.py"
Cohesion: 0.08
Nodes (37): User decision, User decision, chunks_per_document_dense(), build_lexical(), eval_world(), leg_order(), lexical_env(), make_world() (+29 more)

### Community 118 - "build_production"
Cohesion: 0.18
Nodes (12): build_production(), ingest_dense(), open_lexical(), rewrite_settings(), test_bind_does_not_write_to_qdrant(), test_bind_refuses_chunk_set_mismatch_with_counts(), test_bind_refuses_identity_and_chunker_mismatch(), test_bind_refuses_when_qdrant_content_changed() (+4 more)

### Community 119 - "load_retrieval_config"
Cohesion: 0.09
Nodes (32): Implementation, Review, T9 — round 1, User decision, Implementation (user-owned runs + agent wrap-up), Review, Review, T5 — round 1 (+24 more)

### Community 120 - "check_hit (fail-closed re-check)"
Cohesion: 0.18
Nodes (10): content-hash-v1 (sole change-detection signal), LocalDocumentRepository, Document manifest and JSON Schema validation, make validate-knowledge, persona_scope spec defect (F2), BgeM3Embedder (optional extra, pinned revision), Embedder Protocol and FakeEmbedder, HeadingChunker and slugify rule (+2 more)

### Community 121 - "Knowledge Schema and Metadata"
Cohesion: 0.20
Nodes (8): Adding a New Language Guide, language_registry.json, Public Assistant Content Boundaries, access_scope, content_language, Knowledge Schema and Metadata, language_scope, lote_languages

### Community 122 - ".answer"
Cohesion: 0.02
Nodes (108): Hard generation cap and budget (R6), Testing / evaluation strategy, Implementation, Review, T4 — round 1, User decision, T4 — Hard generation cap and per-request budget, Verification (+100 more)

### Community 123 - "015 — Prompt v2 Requirements"
Cohesion: 0.07
Nodes (28): 015 — Prompt v2 Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+20 more)

### Community 124 - "QdrantIndexStore"
Cohesion: 0.22
Nodes (10): Local Qdrant Docker Compose service, Make command surface (setup, lint, typecheck, test, verify), Python monorepo foundation (FastAPI, uv, Makefile), Typed runtime Settings (Pydantic Settings), Spec 001 Project Foundation (implemented), IndexSettings and mismatch refusal, UUIDv5 point identity (INGESTION_NAMESPACE), QdrantIndexStore (+2 more)

### Community 125 - "Baseline runner and result JSON"
Cohesion: 0.22
Nodes (8): Baseline runner and result JSON, build_access_filter (single filter builder), check_hit (fail-closed re-check), DenseRetriever, Read-only golden loader (stand-in for Spec 006), Document-level metrics (HitRate, Recall, MRR, random k/N), safe_text output sanitizer, Real BGE-M3 baseline (user-owned, pending)

### Community 126 - "006 Evaluation Framework Tasks"
Cohesion: 0.24
Nodes (8): Legacy goldens.py Compatibility Wrapper, Legacy Baseline Snapshot Test, Governed Suite Loader, 006 Task Reviews, 006 Evaluation Framework Tasks, T1 Snapshot, Models, Loader, T8a Deferred Fixes, T8b Docs and Handoff

### Community 127 - "NAATI CCL booking, fees, cancellation, results and credential validity"
Cohesion: 0.29
Nodes (10): NAATI CCL booking, fees, cancellation, results and credential validity, One week advance booking, 75% refund for cancellation one hour before, CCL test fee A$814, Credential validity five years from 9 August 2022, myNAATI, Expired credential not extended, Rescheduling up to eight days before test (+2 more)

### Community 128 - "eval-security"
Cohesion: 0.25
Nodes (7): RetrievalAuthorizationError.document_id, eval-security, Forbidden Point Variants, Authorization Hard Gate, Throwaway Security Index (w2a-sectest-*), T5 Security Gate, Authorization Rules

### Community 129 - "precedence"
Cohesion: 0.22
Nodes (8): last_reviewed_at, precedence, business_information, language_specific_exam_policy, migration_points_and_visa_rules, official_exam_rules, rules, schema_version

### Community 130 - "Phase 1 - Production-oriented RAG"
Cohesion: 0.12
Nodes (19): BM25, Deterministic regression gates, FastAPI skeleton, Golden, refusal and security cases, HitRate@5, Roadmap 1 - Project foundation, Roadmap 5 - Evaluation framework, Roadmap 6 - Hybrid retrieval (+11 more)

### Community 131 - "NAATI CCL candidate rules and test-day setup"
Cohesion: 0.33
Nodes (9): NAATI CCL candidate rules and test-day setup, Direct first-person speech requirement, Report technical incidents within 24 hours, NAATI, Online proctoring with separate phone or tablet, Prohibited materials and tools, Recording under 20 minutes, One repeated segment per dialogue without penalty (+1 more)

### Community 132 - "sys"
Cohesion: 0.29
Nodes (9): discover_skills(), expected_tree(), find_problems(), inject_frontmatter(), main(), managed_skills(), read_tree(), remove() (+1 more)

### Community 133 - "EligibilityPolicy / GUEST_PUBLIC_POLICY"
Cohesion: 0.29
Nodes (7): EligibilityPolicy / GUEST_PUBLIC_POLICY, Security fixtures (valid but ineligible), config/ingestion.yaml and RuntimeSettings, Ingestion pipeline (target vs current state diff), AccessContext and Role (core), resolve_access / ResolvedAccess, W2A_TENANT_ID server tenant setting

### Community 134 - "Product Context"
Cohesion: 0.25
Nodes (8): Phase 2 basic analytics, Assistant behavior rules, Product Context, English and Malayalam language scope, Future personas, Phase 1 guest-only scope, Way2Australia AI product, Source-of-truth priorities

### Community 135 - "ResolvedAccess"
Cohesion: 0.06
Nodes (31): Design summary, Phase 2 compatibility / migration, `ResolvedLote` and validation (R2), Requirements traceability, Security / authorization, Design summary, Acceptance criteria, Dependencies (+23 more)

### Community 136 - "verify_budget.py"
Cohesion: 0.15
Nodes (15): T6 — API startup, readiness endpoint, fake mode and `make api`, Verification, agent_key(), _budget(), count_run(), decide(), _dedupe_window_s(), in_repo() (+7 more)

### Community 137 - "DroppedClauseLexical"
Cohesion: 0.13
Nodes (5): _DefectiveStage, DroppedClauseLexical, DroppedLoteClauseLexical, defective(), defective()

### Community 138 - "NAATI CCL test format, scoring and results"
Cohesion: 0.39
Nodes (8): NAATI CCL test format, scoring and results, NAATI CCL test, Deduction-based assessment, Begin interpreting within five seconds of chime, NAATI, CCL is not professional interpreter certification, Pass requirement 63/90 overall and 29/45 per dialogue, Results within 4-6 weeks

### Community 139 - "PromptRegistry"
Cohesion: 0.05
Nodes (57): Implementation, T2 — round 2, User decision, Components / boundaries, Generation result 1.2 (R5), Owner labels (R7), Prompt selection (R4), Prompt v2 (R2) (+49 more)

### Community 140 - "Roadmap 10 - Grounded generation + citations"
Cohesion: 0.25
Nodes (8): Authorization regression and staff canary, BGE-M3 (roadmap), Citation manipulation tests and input/cost limits, Backend-owned citation validation, Roadmap 4 - Dense retrieval baseline, Roadmap 12 - Security, Prompt injection and poisoned retrieved content tests, Public access filter

### Community 141 - "Evaluation Package (evaluation/)"
Cohesion: 0.38
Nodes (6): Evaluation Candidates File, Evaluation Package (evaluation/), Evaluation Suite and Case-type Schemas, validate-evaluation, T2 Schemas and validate-evaluation, T7 Candidates

### Community 142 - "eval-retrieval"
Cohesion: 0.29
Nodes (7): eval-retrieval, Retrieval Result Document 2.0, Section-level Metrics, Slices and small_sample, Unanswerable Reporting, T3 Retrieval Runner, T4 Unanswerable Reporting

### Community 143 - "Retrieval fallback (Spec 008, D056-D062)"
Cohesion: 0.07
Nodes (36): Answerability / insufficient-evidence decision, Authorization applied inside each retriever before fusion, never after RRF, reranking or generation, Authorization filter is part of the Qdrant query so unauthorized points never leave the store, Amazon Bedrock generation, bm25 builds no embedder and no Qdrant client, check_hit (fail-closed re-check, second line of defense), Citation validation, Context builder (planned) (+28 more)

### Community 144 - "Phase 0 - Project bootstrap"
Cohesion: 0.29
Nodes (7): AGENTS.md, Claude adapter, Initial specs, Phase 0 - Project bootstrap, Project context files, SDD workflow (Spec 003 task-gated agent workflow), Stable command interface

### Community 145 - "Vocabulary, flashcards and free access"
Cohesion: 0.29
Nodes (6): Vocabulary, flashcards and free access, Spaced-repetition flashcards, Free access allowance, 12 subject domains plus General vocabulary, Approved public learning samples, Sample neighbour-greeting dialogue

### Community 146 - "make retrieve"
Cohesion: 0.15
Nodes (14): results.py, compare.py (reads 1.0, 2.0, 2.1; quality gate; identity refusals), D061 fallback marking, eval-compare exit 0 pass, 1 gate failure, 2 refusal, WARNING flipped hit->miss / miss->hit lines (<case_id> v<case_version>), Gate: fail if more than 1 fewer hit cases or MRR drop above 1/n, Fallback path latency marked 'includes failed dense attempt' (informational), Not-comparable refusals (suite, case sets, top_k, fake, collection, index_version, embedder, lexical index, mixed served strategies), BASE and CANDIDATE variables (+6 more)

### Community 147 - "Evaluation Framework Goal"
Cohesion: 0.33
Nodes (6): 006 Evaluation Framework Design, Decision Brief Q1-Q10, 006 Evaluation Framework Requirements, Evaluation Framework Goal, 006 Spec Retrospective Review, Retrospective Round 1 PASS

### Community 148 - "Versioning and Releases"
Cohesion: 0.33
Nodes (5): Evaluation case_id and case_version, Versioning and Releases, document_id and document_version, Phase 2 Knowledge Release Candidates, Release seed-v1

### Community 149 - "test_cli_config.py"
Cohesion: 0.14
Nodes (20): clean_env(), _factory(), _run(), test_agrees_with_day1_baseline(), test_builds_exactly_one_embedder_per_run(), test_collection_base_comes_from_environment(), test_config_refuses_missing_or_floating_revision(), test_config_refuses_unknown_field_and_missing_file() (+12 more)

### Community 150 - "pathlib"
Cohesion: 0.07
Nodes (7): live_client(), test_clis_load_recursive_config(), test_schema_1_0_still_loads_heading(), test_schema_1_1_loads_recursive_arm(), live_client(), ensure_live_qdrant(), live_client()

### Community 151 - "Spec 004 retrospective round 1 (PASS)"
Cohesion: 0.40
Nodes (5): Spec 004 retrospective round 1 (PASS), Spec 004 Ingestion baseline (verified), retrieval package (dense baseline), Spec 005 retrospective round 1 (PASS), Spec 005 Dense retrieval baseline (verified)

### Community 152 - "eval-compare"
Cohesion: 0.40
Nodes (4): eval-compare, Quality Gate (1 case, MRR 1/n), Release Candidates Need Compare-shared-cases, T6 eval-compare

### Community 153 - "Payments, account access and support boundaries"
Cohesion: 0.40
Nodes (4): Public contact channels, Payments, account access and support boundaries, Payments non-refundable, One active login session

### Community 154 - "Home Affairs credentialled community language points"
Cohesion: 0.70
Nodes (5): Home Affairs credentialled community language points, 5 points for credentialled community language, Australian Department of Home Affairs, Refer to Home Affairs or migration adviser, No automatic visa eligibility from passing CCL

### Community 155 - "DenseRetriever"
Cohesion: 0.04
Nodes (93): Spec status table (full rows, as of 2026-11-07), 007 — Hybrid Retrieval Design, Alternatives / deferred decisions, As-built notes, Components / boundaries, Data flow, Design summary, Error and failure behavior (+85 more)

### Community 156 - "Spec 012 — task reviews"
Cohesion: 0.09
Nodes (22): A. Result-file checks (agent, from the files), Approved thresholds and choice rule (user, 2026-11-13, verbatim), B. Refusal breakdown (status, reason, sub_reason), C. Deadline: generation 32 s against `deadline_s: 30`, Commands as run (correction), D. Spot check, Implementation, Implementation (+14 more)

### Community 157 - "test_context.py"
Cohesion: 0.24
Nodes (17): builder(), hit(), test_all_stats_counts(), test_block_larger_than_max_chars_is_dropped_never_cut(), test_config_requires_positive_values(), test_deterministic(), test_different_text_is_kept(), test_empty_input() (+9 more)

### Community 158 - "Mission"
Cohesion: 0.50
Nodes (4): Mission, Phase 1 public/guest vs Phase 2 Knowledge Operations, Mission purpose: grounded multilingual RAG assistant, Useful product, engineering learning, portfolio evidence

### Community 159 - "Way2Australia public offering and assistant scope"
Cohesion: 0.50
Nodes (3): Coaching is optional, Way2Australia public offering and assistant scope, English-Malayalam CCL preparation offering

### Community 160 - "Materials and dialogue practice"
Cohesion: 0.50
Nodes (4): 120+ practice dialogues, Materials and dialogue practice, Recordings stay in browser, No automatic score in ordinary practice

### Community 161 - "json"
Cohesion: 0.09
Nodes (20): load_schemas(), test_existing_schema_is_referenced_not_copied(), test_missing_schema_is_configuration_error(), test_per_type_required_field_enforced(), test_schema_files_are_valid_draft_2020_12(), test_valid_rows_pass(), copy_suite(), live_dataset_path() (+12 more)

### Community 167 - "Frontend stack"
Cohesion: 0.67
Nodes (3): Frontend stack, Next.js, TypeScript

### Community 168 - "StackHolder"
Cohesion: 0.06
Nodes (34): Cross-task consistency, Review, T5 — Serving package: config, locks, stack holder, re-open, readiness model, Verification, As-built notes, Breaker interaction (`retrieval/fallback.py`, D093 amended), Components / boundaries, `KeepWarm` (`serving/keepwarm.py`, R12) (+26 more)

### Community 169 - "test_graphify_guard.py"
Cohesion: 0.16
Nodes (4): test_settings_uses_wrapper(), TestMain, TestSimpleCommands, TestSkipNudge

### Community 170 - "Canonical document metadata"
Cohesion: 0.67
Nodes (3): Canonical document metadata, Chunk metadata, Source authority precedence

### Community 179 - "way2australia-rag"
Cohesion: 0.67
Nodes (3): way2australia-api, way2australia-core, way2australia-rag

### Community 189 - "test_answer_route.py"
Cohesion: 0.08
Nodes (36): BlockingGenerator, open_client(), post(), RaisingGenerator, _StallClient, test_422_does_not_echo_a_sentinel_query(), test_a_body_within_the_limit_is_replayed(), test_active_lote_is_accepted() (+28 more)

### Community 191 - "write"
Cohesion: 0.14
Nodes (21): compare_continuity(), _fmt_key(), _load_raw(), main(), read_result(), test_2_2_bm25_without_a_lexical_object_is_refused(), test_committed_1_0_versus_2_0_passes_with_identity_rules(), test_committed_baseline_compared_with_itself_passes() (+13 more)

### Community 192 - "security_eval.py"
Cohesion: 0.07
Nodes (46): Implementation, Review, T8 — round 1, User decision, T10 — Documentation, decisions and hand-off, Verification, Implementation, Review (+38 more)

### Community 193 - "016 — CI/CD Requirements"
Cohesion: 0.07
Nodes (26): 016 — CI/CD Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+18 more)

### Community 196 - "test_content_hash.py"
Cohesion: 0.24
Nodes (13): _copy_seed(), h(), _load(), test_absent_optional_fields_hash_as_null(), test_body_change_changes_content_hash(), test_content_hash_is_stable_and_pinned(), test_crlf_and_lf_bodies_hash_identically(), test_lote_languages_keep_stored_order() (+5 more)

### Community 197 - "test_stack.py"
Cohesion: 0.11
Nodes (38): factory(), _stack_factory(), factory(), open_serving_stack(), ServingInputs, test_run_once_skips_within_the_interval_and_warms_when_idle(), ask(), Clock (+30 more)

### Community 198 - "make retrieve"
Cohesion: 0.11
Nodes (20): make retrieve, resolve_access (only role-to-policy mapping), ResolvedAccess(policy, tenant_id), docker compose up -d / down (local Qdrant), Environment: QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION_BASE, W2A_TENANT_ID, Hybrid hit lines show per-leg ranks dense=<rank|-> bm25=<rank|->; truncation note above 64 distinct terms, Lexical file <W2A_LEXICAL_INDEX_DIR>/<collection>.sqlite (default .local/lexical, git-ignored), No option for role, scope or tenant; access is always guest/public for W2A_TENANT_ID (+12 more)

### Community 199 - "FakeGenerator"
Cohesion: 0.04
Nodes (72): internal(), test_citation_and_evidence_are_copied_field_by_field(), test_every_internal_member_has_a_public_mapping(), test_reason_mapping(), test_status_mapping(), Acceptance criteria, R11 — Public response contract, _is_refusal() (+64 more)

### Community 201 - "RetrievalConfig"
Cohesion: 0.04
Nodes (40): R8 — Strategy and config (`retrieval/strategy.py`, `config/retrieval.yaml`), T2 — v2 dense baseline (user-owned gate), Verification, Acceptance criteria, Acceptance criteria, Decision Brief (2026-10-29), R1 — Failure classification, R2 — Qdrant timeouts (+32 more)

### Community 202 - "LoadedSuite"
Cohesion: 0.08
Nodes (27): Implementation, Review, T3 — round 1, User decision, active_unanswerable_cases(), select_security_cases(), CaseBase, CaseStatus (+19 more)

### Community 203 - "test_opening_lifecycle.py"
Cohesion: 0.10
Nodes (19): ingest(), CountingClient, CountingReranker, Factory, ingested(), lexical_closes(), open_with(), RerankerFactory (+11 more)

### Community 205 - "013 — HTTP Route and Serving Policy Requirements"
Cohesion: 0.06
Nodes (34): 013 — HTTP Route and Serving Policy Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+26 more)

### Community 206 - "test_goldens.py"
Cohesion: 0.33
Nodes (8): test_declared_release(), test_filtering_in_temporary_suite(), test_invalid_line_names_file_and_line_only(), test_path_escaping_repo_root_refused(), test_real_suite_loads_every_golden_case_and_leaves_evaluation_unchanged(), test_release_id_mismatch_refused(), tree_hashes(), write_suite()

### Community 207 - "make index-lexical"
Cohesion: 0.08
Nodes (32): D060 Standalone lexical freshness, Standalone freshness proves lexical file matches repository, not live Qdrant (D060), lexical/cli.py (make index-lexical writes only git-ignored file), Lexical file is a derived artifact, one per collection, bound by identity and chunk digest, freshness.py (verify_fresh, chunk digest recomputed from repository), lexical/ package (Spec 007), store.py (SQLite FTS5: chunks table, chunk_terms FTS5 table, settings row; LexicalIndex.open, bind_to, search), tokenizer.py (lexical-v1) (+24 more)

### Community 208 - "test_eligibility.py"
Cohesion: 0.23
Nodes (15): eligible_ids(), make_document(), test_active_approved_public_document_is_eligible(), test_language_filter_narrows_eligible_documents_only(), test_language_metadata_does_not_broaden_access(), test_local_repository_applies_the_policy_query(), test_non_active_lifecycle_is_excluded(), test_non_approved_status_is_excluded() (+7 more)

### Community 209 - "Spec 005 dense retrieval baseline"
Cohesion: 0.14
Nodes (18): AccessContext, Role, W2A_TENANT_ID, make retrieval-baseline legacy frozen, BGE-M3 device mps not pinned (D038), Spec 005 retrospective findings F3-F5, Next step 2: real BGE-M3 baseline committed, experiments/results/retrieval-baseline-idx-v1-20261023T063534Z.json real BGE-M3 baseline, Spec 005 dense retrieval baseline, Spec 005 status: verified 2026-10-23 merged b33462e (+10 more)

### Community 210 - "Spec 005 dense retrieval baseline"
Cohesion: 0.13
Nodes (26): DenseIndex, build_access_filter, check_hit, DenseRetriever, FallbackRetriever and open_retrieval wiring (merged 1107b67), make retrieve guest/public CLI, Strategy Protocol, BM25Retriever, rrf_fuse, HybridRetriever, Known issue: no circuit breaker, ~3 s per query with hanging Qdrant, Spec 008 retro F1: open-time outage makes BM25 serve whole run, Spec 008 retro F4: duplicated standalone open wiring, Next step 7: Spec 008 hand-off carry-overs for HTTP route spec (circuit breaker, startup policy, 5xx, freshness cost, async check, client lifecycle) (+18 more)

### Community 211 - "marker_report"
Cohesion: 0.23
Nodes (12): marker_report(), _repo(), _support(), test_explicit_lote_wins_over_the_registry(), test_explicit_lote_without_markers_counts_nothing(), test_load_markers_rejects_a_malformed_table(), test_malformed_markers_file_is_a_configuration_error(), test_marker_hits_count_distinct_tokens() (+4 more)

### Community 212 - "D050 SQLite FTS5 lexical store, not Qdrant sparse vectors (Spec 007)"
Cohesion: 0.19
Nodes (15): make index-lexical, lexical package: lexical-v1 tokenizer, FTS5 store, builder, standalone bm25 without Qdrant or extra (IndexIdentity, freshness), Known issue: verify_fresh asyncio.run in event loop, Known issue: BM25 statistics corpus-wide per file; needs per-scope files for roles, Known issue: freshness check rereads every document, Malayalam BM25 limit: exact tokens only, no stemming, D010 Qdrant primary, SQLite FTS5 fallback (+7 more)

### Community 213 - "test_prompt_switch.py"
Cohesion: 0.07
Nodes (81): Implementation, Review, T7 — round 1, User decision, Decision, Implementation, Review, T6 — round 1 (+73 more)

### Community 214 - "generation_poisoned_evidence"
Cohesion: 0.18
Nodes (13): Security / authorization, Findings, Verification run, Implementation, T5 — `make eval-generation`, generation security checks and candidates, Verification, generation_citation_manipulation(), retrieve() (+5 more)

### Community 215 - "Readiness"
Cohesion: 0.07
Nodes (22): get_ready(), Implementation, T5 — round 1, User decision, Readiness, ReadinessSnapshot, GatedEmbedder, GatedReranker (+14 more)

### Community 216 - "test_concurrency.py"
Cohesion: 0.15
Nodes (10): down_client(), write_serving(), _burst(), _Clock, _comparable(), _ready_app(), _Switch, test_concurrent_requests_match_the_same_request_alone() (+2 more)

### Community 217 - "test_serving_config.py"
Cohesion: 0.08
Nodes (36): `config/serving.yaml` schema 1.1, Interfaces / models, Log line (`logs.py`), Implementation, Review, T2 — round 1, User decision, T2 — Serving configuration 1.1 and budget checks (+28 more)

### Community 218 - "test_suite_v5.py"
Cohesion: 0.15
Nodes (12): clean_env(), manifest(), rows(), test_candidate_decisions_and_promotions(), test_eval_generation_default_suite_is_v5(), test_eval_retrieval_default_suite_is_v5(), test_eval_security_default_suite_is_v5(), test_justins_decisions_are_applied() (+4 more)

### Community 219 - "graphify_guard.py"
Cohesion: 0.18
Nodes (8): is_non_code(), main(), _repo_root(), search_targets(), skip_nudge(), simple_commands(), _strip_wrappers(), _substitutions()

### Community 220 - "T6 — suite v4 (round 1, stage 4)"
Cohesion: 0.22
Nodes (9): Commands for the user (not run by the agent), Implementation, Open items before the T6 task review, Owner and fluent-speaker review, 2026-11-13 (user decisions, verbatim), Suite v4 contents, T6 — suite v4 (round 1, stage 4), Test changes (each listed), User decisions (2026-11-13, after stage 4) (+1 more)

### Community 221 - "lifespan.py"
Cohesion: 0.06
Nodes (33): _check_lexical(), _close_generator(), exit_process(), _Loader, make_lifespan(), lifespan(), PhaseOne, _refuse_fake_providers() (+25 more)

### Community 222 - "MonkeyPatch"
Cohesion: 0.14
Nodes (23): Closed by Spec 016 (moved 2026-12-14, T7), Shared security CLI run (`test_security_eval.py`), Acceptance criteria, Goal, Implementation, Implementation, Implementation, Review (+15 more)

### Community 223 - "versions"
Cohesion: 0.29
Nodes (6): schema_version, versions, files, prompt_id, prompt_version, sha256

### Community 224 - "016 — CI/CD Design"
Cohesion: 0.10
Nodes (19): 016 — CI/CD Design, Alternatives / deferred decisions, Components / boundaries, Data flow, Decisions to record (T5), Design summary, Error and failure behavior, Interfaces / models (+11 more)

### Community 225 - "test_bound_path_refuses_lexical_v1_under_lexical_v2"
Cohesion: 0.08
Nodes (16): assert_tokenizer_refusal(), CountingClient, _Guard, guard_opens(), wrapping(), guest(), pub(), retriever_for() (+8 more)

### Community 226 - "Spec 002 document model and repository"
Cohesion: 0.09
Nodes (23): Completion: retrospective, Spec-Review commit, merge, verified status, Spec orchestrator loop (route, role subagents, user approval, merge), GET /health endpoint, make setup, packages core/rag/observability skeletons, task-gated spec skills and skills-sync, task State lifecycle and spec/NNN branches, uv workspace and uv.lock (+15 more)

### Community 227 - "hybrid"
Cohesion: 0.06
Nodes (49): T4 — Distinct-document metrics, result 2.3 and cross-index compare, Verification, 011 — Multilingual Reranking Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+41 more)

### Community 228 - "Round 1 — 2026-11-13"
Cohesion: 0.18
Nodes (10): Cross-task consistency, Deviations from the approved plan, Documentation reconciled, Final handoff, Notes for the next spec, Protected-data check, Remediation required, Round 1 — 2026-11-13 (+2 more)

### Community 229 - "LockedReranker"
Cohesion: 0.08
Nodes (22): Model locks (R7), Design summary, `LockedEmbedder` / `LockedReranker` (`serving/locks.py`), Package / file placement, Acceptance criteria, Dependencies, Goal, Cross-task consistency (+14 more)

### Community 231 - "015 — Prompt v2 Tasks"
Cohesion: 0.14
Nodes (13): 015 — Prompt v2 Tasks, T2 — Prompt `answer` v2 and `handling`, T3 — Prompt selection, T6 — Public contract and log line, T7 — Prompt-switch checker, T8 — User-run v1/v2 comparison and default prompt, T9 — Documentation, decisions and final verification, Verification (+5 more)

### Community 233 - "test_ask_cli.py"
Cohesion: 0.24
Nodes (8): clean_env(), config_copy(), indexed(), test_anthropic_without_a_model_id_exits_two(), test_bedrock_without_a_model_id_exits_two(), test_configuration_errors_exit_two(), test_help_and_advice_name_all_three_generators(), test_no_generator_and_null_default_exits_two_without_touching_qdrant()

### Community 236 - "Target repository shape (apps, packages, knowledge, sources, evaluation, tests, config, experiments, analytics, prompts, docs, infra)"
Cohesion: 0.17
Nodes (12): AccessContext(role, tenant_id) with blank tenant refused, Future agent folders intentionally not created, apps/api (FastAPI application layer), apps/web (Next.js/TypeScript frontend: recruiter assistant, RAG Lab, engineering views), core/access.py (Role, frozen AccessContext), guest_access, Knowledge model metadata (document_id, document_version, tenant_id, access_scope, lote_languages, content_language, source_authority...), No language filter, score threshold or reranking yet (+4 more)

### Community 237 - "test_route_hides_forbidden_documents_on_every_serving_path"
Cohesion: 0.22
Nodes (7): _answer_logs(), _assert_clean(), _clients(), _document_ids(), test_route_hides_forbidden_documents_on_every_serving_path(), _trip_breaker(), _wait_ready()

### Community 238 - "serving.yaml"
Cohesion: 0.10
Nodes (19): breaker, cooldown_s, failure_threshold, budget, embed_cap_s, min_generation_s, request_s, rerank_cap_s (+11 more)

### Community 239 - "tokenizer.py"
Cohesion: 0.10
Nodes (19): Implementation, Review, T3 — round 1, User decision, Carry-over clean-ups (R11), Implementation, chunk_identity(), _insert() (+11 more)

### Community 240 - "Round 1 — 2026-12-10"
Cohesion: 0.17
Nodes (11): 015 — Prompt v2 Spec Review (retrospective), Architecture and security notes, Documentation reconciled, Final handoff, Findings, Protected-data check, Remediation required, Round 1 — 2026-12-10 (+3 more)

### Community 241 - "007 — Hybrid Retrieval Tasks"
Cohesion: 0.17
Nodes (11): 007 — Hybrid Retrieval Tasks, Notes for the retrospective, Out of this spec, T1 — Evaluation Suite `public-eval-v2`, T7 — `eval-compare` identity rules, T8 — Security gate for BM25 and hybrid, Docker isolation test, T9 — Strategy comparison and default-strategy decision (user-owned gate), Verification (+3 more)

### Community 242 - "os"
Cohesion: 0.11
Nodes (9): Findings, Implementation, Review, T1 — round 1, User decision, _no_aws_environment(), _run_make(), test_empty_collection_exits_nonzero_under_flag() (+1 more)

### Community 244 - "security_index.py"
Cohesion: 0.09
Nodes (22): R11 — Security gate (`security_index.py`, `security_eval.py`), Implementation, Review, T4 — round 1, User decision, _security(), select_security_queries(), build_security_index() (+14 more)

### Community 246 - "DocumentRepository Protocol (async)"
Cohesion: 0.33
Nodes (6): DocumentRepository Protocol (async), KnowledgeDocument model, Spec 002 retrospective round 1, Spec 002 task review log (T3-T9), Spec 002 Document model and repository (verified), Acceptance dry run on Spec 002 T3

### Community 251 - "Round 1 — 2026-11-03"
Cohesion: 0.20
Nodes (9): 009 — Chunking Experiments: Retrospective Review, Documentation reconciled, Extra checks (user-requested), Final handoff, Patterns in `task-reviews.md`, Protected-data check, Remediation required, Round 1 — 2026-11-03 (+1 more)

### Community 252 - "Round 1 — 2026-11-04"
Cohesion: 0.17
Nodes (11): 010 — Multilingual Retrieval: Retrospective Review, Deviations from the approved plan, Documentation reconciled, Final handoff, Findings, Notes for the next spec, Patterns in `task-reviews.md`, Protected-data check (+3 more)

### Community 253 - "Round 1 — 2026-12-07"
Cohesion: 0.18
Nodes (10): 014 — Retrieval Time Bound Retrospective, Documentation reconciled, Final handoff, Findings, Notes for the next spec, Protected-data check, Remediation required, Round 1 — 2026-12-07 (+2 more)

### Community 254 - "retrieval_identity"
Cohesion: 0.18
Nodes (10): Commands as run by the user (2026-11-13, on `a0869a5`, clean tree), Implementation, Recorded elsewhere, Result-file checks (agent, from the JSON), Review, T6 files for the reviewer, T6 — v4 runs recorded (round 1, stage 5), User decision (2026-11-13, T6 approved; verbatim) (+2 more)

### Community 255 - "generators"
Cohesion: 0.28
Nodes (4): generators(), build(), lexical_handles(), serving_environment()

### Community 256 - "Round 1 — 2026-12-14"
Cohesion: 0.17
Nodes (11): 016 — CI/CD Spec Review (retrospective), Architecture and security notes, Documentation reconciled, Final handoff, Notes for the next spec, Protected-data check, Remediation required, Round 1 — 2026-12-14 (+3 more)

### Community 257 - "013 — Task Reviews"
Cohesion: 0.20
Nodes (9): 013 — Task Reviews, Implementation, T7 — round 1, T7 — round 2, T8 — round 1, User decision, User decision, User decision (+1 more)

### Community 258 - "FallbackRetriever"
Cohesion: 0.08
Nodes (27): Fallback authorization invariant (same ResolvedAccess), BM25Retriever (identity, lexical), classify_model_error, classify_qdrant_error, Qdrant client lifecycle gap, eval-compare by served strategy (mixed refused), FallbackRetriever, Hugging Face error shapes (T1 As-built) (+19 more)

### Community 260 - "016 — CI/CD Tasks"
Cohesion: 0.12
Nodes (13): Workflow contract test (`tests/test_ci_workflow.py`), 016 — CI/CD Tasks, T3 — v1 reference fixtures for `test_suite_v2.py`, T4 — Workflow, model-free check and contract test, T5 — Skills and `WORKFLOW.md`: integration tests in the local loop, T6 — User-run GitHub Actions check, T7 — Documentation, decisions and final verification, Verification (+5 more)

### Community 262 - "Eligible failures: Qdrant connect/network, Qdrant timeout, model load/download failure with network __cause__"
Cohesion: 0.32
Nodes (8): classify_model_error, classify_qdrant_error, D057 Fallback eligibility classification, D062 5xx not eligible, Eligible failures: Qdrant connect/network, Qdrant timeout, model load/download failure with network __cause__, FallbackReason (qdrant_unavailable, qdrant_timeout, model_unavailable), RetrievalUnavailableError(reason), Non-fallback failures exit 2 (missing extra, model failure w/o network cause, HTTP error status, missing collection, mismatch, stale lexical file, authorization error)

### Community 266 - "T6 — preparation (round 1)"
Cohesion: 0.25
Nodes (8): Cost estimate (cost guard's own logic, no network), Implementation, Not yet done / waiting, Preconditions (checks that do not touch the Anthropic API), Proposed, awaiting user approval (NOT approved, NOT recorded as approved), Proposed commands (run from the repo root, in your own shell), T6 — preparation (round 1), User-run smoke gate (recorded verbatim, 2026-11-13; no key)

### Community 267 - "test_transcript_metrics.py"
Cohesion: 0.32
Nodes (4): _assistant(), test_api_request_rows_are_not_counted_twice(), test_command_kinds(), _user_error()

### Community 268 - "Authorization enforced before generation"
Cohesion: 0.29
Nodes (6): Authorization model (guest/public), Graceful degradation, Poisoned public document fixture, Security plan (threats and controls), SQLite FTS5 fallback, Staff-only canary fixture

### Community 269 - "T6 — model choice, default config and v4 candidates (round 1, stage 3)"
Cohesion: 0.33
Nodes (6): Implementation, Known issues recorded (verified against the result files and dataset), Safe-redirect proposal (proposal only; nothing changed), Suite v4 candidates for review (PROPOSED; none approved; no dataset edited; `public-eval-v4` not created), T6 — model choice, default config and v4 candidates (round 1, stage 3), User decision (2026-11-13, verbatim)

### Community 270 - "canonical_json"
Cohesion: 0.47
Nodes (4): canonical_json(), _canonical_value(), _canonical_value_mapping(), test_canonical_json_is_sorted_compact_and_keeps_unicode()

### Community 271 - "reranked_run"
Cohesion: 0.33
Nodes (6): reranked_run(), test_result_2_5_keys_with_a_reranker(), test_skip_counts_by_reason_and_stage_and_path(), test_truncation_counts_cover_every_measured_query(), test_warm_up_load_joins_warmup_and_never_the_percentiles(), test_warmup_skip_is_recorded_and_not_counted_as_measured()

### Community 272 - "make_payload"
Cohesion: 0.47
Nodes (4): test_hybrid_leg_ranks_use_document_rank_and_null_for_absence(), chunk(), retrieve(), make_payload()

### Community 273 - "T6 — Security gate over the fallback paths"
Cohesion: 0.40
Nodes (5): Security gate five paths, result 1.2, _UnavailableDense (harness-only fault injection), T6 security bm25 seed-subset check instead of verify_fresh, T6 — Security gate over the fallback paths, Verification

### Community 274 - "Way2Australia AI Platform Master Implementation Plan"
Cohesion: 0.14
Nodes (14): Roadmap 2 - Document model + repository, KnowledgeDocument, Manifest/schema validation, Way2Australia AI Platform Master Implementation Plan, Phase 1 Definition of Done, Document manifest, DocumentRepository, LocalDocumentRepository (+6 more)

### Community 276 - "test_hybrid_closes_retrieval_when_answer_errors"
Cohesion: 0.40
Nodes (4): test_hybrid_closes_retrieval_when_answer_errors(), fail(), test_hybrid_with_fake_reranker_closes_retrieval_on_success(), track_open()

### Community 278 - "Roadmap 3 - Ingestion baseline"
Cohesion: 0.67
Nodes (4): Content hashing, Idempotent ingestion, Roadmap 3 - Ingestion baseline, Preview indexing

### Community 284 - "014 — Retrieval Time Bound Design"
Cohesion: 0.20
Nodes (9): 014 — Retrieval Time Bound Design, Alternatives / deferred decisions, Budget decision (recorded), Error and failure behavior, Observability, Phase 2 compatibility / migration, R18 — cap derivation, Testing / evaluation strategy (+1 more)

### Community 287 - "016 — CI/CD Task Reviews"
Cohesion: 0.08
Nodes (23): As-built notes, Deviations from the approved plan, 016 — CI/CD Task Reviews, Cold run (T4 approval push 941378b — user report, 2026-12-12), Implementation, Implementation, Implementation, Post-merge records (orchestrator) (+15 more)

### Community 303 - "typing"
Cohesion: 0.04
Nodes (28): AccessScope, ApprovalStatus, LanguageScope, LifecycleStatus, SourceAuthority, Generator, _classify_one(), _retry_after_s() (+20 more)

## Ambiguous Edges - Review These
- `Task-gated agent workflow loop` → `graphify skill pointer`  [AMBIGUOUS]
  .claude/CLAUDE.md · relation: conceptually_related_to

## Knowledge Gaps
- **379 isolated node(s):** `way2australia-api`, `way2australia-core`, `way2australia`, `way2australia-observability`, `spec/NNN branch and Spec-Task trailers` (+374 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 2726 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **80 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)` connect `Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)` to `Eligible failures: Qdrant connect/network, Qdrant timeout, model load/download failure with network __cause__`, `ResolvedAccess`, `Target repository shape (apps, packages, knowledge, sources, evaluation, tests, config, experiments, analytics, prompts, docs, infra)`, `make index-lexical`, `Ingestion (Phase 1 baseline, Spec 004)`, `Retrieval fallback (Spec 008, D056-D062)`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Are the 100 inferred relationships involving `open_retrieval()` (e.g. with `Closed by Spec 013 (moved 2026-11-27, T9)` and `Implementation detail by spec (as merged)`) actually correct?**
  _`open_retrieval()` has 100 INFERRED edges - model-reasoned connections that need verification._
- **What connects `way2australia-api`, `way2australia-core`, `way2australia` to the rest of the system?**
  _379 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_compare.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12480169222633528 - nodes in this community are weakly interconnected._
- **Why does `Change log` connect `DenseRetriever` to `security_eval.py`, `CURRENT_STATE.md current state document`, `ResolvedAccess`, `test_lexical_cli.py`, `LocalDocumentRepository`, `compare.py`, `LexicalIndex`, `baseline_cli.py`, `007 — Hybrid Retrieval Requirements`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 51 inferred relationships involving `LocalDocumentRepository` (e.g. with `_check_lexical()` and `fake_lexical()`) actually correct?**
  _`LocalDocumentRepository` has 51 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Task-gated agent workflow loop` and `graphify skill pointer`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._