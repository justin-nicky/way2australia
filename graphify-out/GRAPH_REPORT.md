# Graph Report - way2australia  (2026-12-14)

## Corpus Check
- 455 files · ~635,395 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 45 file(s) not represented in the graph (top: (none) 21, .jsonl 21, .mdc 1)

## Summary
- 8296 nodes · 25878 edges · 314 communities (238 shown, 76 thin omitted)
- Extraction: 75% EXTRACTED · 25% INFERRED · 0% AMBIGUOUS · INFERRED: 6483 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2619e778`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_compare.py
- test_deadline.py
- RetrievalResult
- DenseIndex
- test_validate.py
- FakeReranker
- test_applicability.py
- test_index.py
- test_time_bound.py
- Factory
- classify_reranker_error
- load_retrieval_config
- test_retrieval_eval.py
- compare.py
- test_lexical_cli.py
- test_suite_v2.py
- LockedEmbedder
- AnswerService
- QdrantIndexStore
- test_retriever.py
- 007 — Hybrid Retrieval Requirements
- test_validate_knowledge.py
- retrieval/test_access.py
- BGE-M3 Adapter
- day1_baseline.yaml
- Spec 004 ingestion baseline
- GeneratorOutput
- test_suite_v3.py
- index_factory
- Evaluation CLI Tests
- test_ask_cli.py
- typing
- ModelGuard
- 010 — Multilingual Retrieval Requirements
- test_lexical_standalone.py
- 009 — Chunking Experiments Requirements
- Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)
- KnowledgeDocument
- ingestion/test_service.py
- test_legacy_baseline_snapshot.py
- Spec 006 evaluation framework
- ingestion/cli.py
- Workflow Reviewer
- LocalDocumentRepository
- 008 — Retrieval Fallback Requirements
- open_retrieval
- 014 — Retrieval Time Bound Requirements
- Ingestion (Phase 1 baseline, Spec 004)
- Stable command surface (target interface; implemented targets listed)
- re
- HeadingChunker
- retrieval_eval.py
- test_generation_eval.py
- collections_abc
- ingestion/errors.py
- DECISIONS.md architecture decision log
- FakeTokenizer
- MonkeyPatch
- ingestion.yaml
- Evaluation Phase 1 framework (Spec 006)
- pytest
- generation_eval.py
- Requirements traceability
- EvaluationConfigurationError
- transcript_metrics.py
- make eval-retrieval
- evaluation/validate.py
- test_manifest_validation.py
- with
- embedder
- Phase 1 RAG query pipeline
- test_lexical_build.py
- asyncio
- _generation
- Evaluation Suite (public-eval-v1)
- test_rerank_eval.py
- test_baseline.py
- embedder
- repositories/__init__.py
- pytest
- test_verify_budget_hook.py
- retrieval.yaml
- test_breaker.py
- live_suite_rows
- FallbackReason
- rerank
- Backend stack
- embedder
- roles
- SQLite FTS5
- Factory
- Roadmap 13 - Graceful degradation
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
- answer.py
- Development Workflow
- FakeEmbedder
- read_result
- Mock assessments, scoring, feedback and review windows
- 012 — Grounded Generation Requirements
- AGENTS.md Project Rules
- generation.yaml
- test_repository_contract.py
- Roadmap 7 - Chunking experiments
- test_strategy_eval.py
- AWS target
- RetrievalConfigurationError
- check_hit (fail-closed re-check)
- Knowledge Schema and Metadata
- Components / boundaries
- 015 — Prompt v2 Requirements
- QdrantIndexStore
- Baseline runner and result JSON
- 006 Evaluation Framework Tasks
- NAATI CCL booking, fees, cancellation, results and credential validity
- eval-security
- precedence
- Phase 1 - Production-oriented RAG
- NAATI CCL candidate rules and test-day setup
- argparse
- EligibilityPolicy / GUEST_PUBLIC_POLICY
- Product Context
- strategy.py
- verify_budget.py
- DroppedClauseLexical
- NAATI CCL test format, scoring and results
- yaml
- Roadmap 10 - Grounded generation + citations
- Evaluation Package (evaluation/)
- eval-retrieval
- Target RAG query flow (User -> FastAPI -> validation -> AccessContext -> LanguageContext -> retrieval -> RRF -> reranker -> context builder -> answerability -> prompt -> Bedrock -> citation validation)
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
- DenseIndex
- Spec 012 — task reviews
- test_context.py
- Mission
- Way2Australia public offering and assistant scope
- Materials and dialogue practice
- test_schemas.py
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
- client_at
- test_content_hash.py
- test_stack.py
- make ingest
- FakeGenerator
- policy
- Review
- LoadedSuite
- test_opening_lifecycle.py
- counting
- 013 — HTTP Route and Serving Policy Requirements
- test_goldens.py
- Retrieval fallback (Spec 008, D056-D062)
- test_eligibility.py
- Spec 005 dense retrieval baseline
- Spec 005 dense retrieval baseline
- test_ci_workflow.py
- Spec 007 hybrid retrieval
- test_prompt_switch.py
- check_target_allowed
- Readiness
- test_concurrency.py
- test_serving_config.py
- lifespan.py
- EvaluationSchemas
- T6 — suite v4 (round 1, stage 4)
- lifespan.py
- MonkeyPatch
- versions
- 016 — CI/CD Design
- test_bound_path_refuses_lexical_v1_under_lexical_v2
- Spec 002 document model and repository
- 011 — Multilingual Reranking Requirements
- Round 1 — 2026-11-13
- stack.py
- .test_rule6_forbidden_text
- test_suite_v4.py
- test_rerank_config.py
- test_route_security.py
- serving.yaml
- tokenizer.py
- Round 1 — 2026-12-10
- Components / boundaries
- test_integration_exit_rule.py
- evaluation/cli.py
- DocumentRepository Protocol (async)
- test_authorization_isolation.py
- Round 1 — 2026-11-03
- generation/conftest.py
- Round 1 — 2026-12-07
- Review
- generators
- SlotPool
- T1 — round 1
- FallbackRetriever
- 016 — CI/CD Tasks
- lexical/ package (Spec 007)
- KeepOpenClient
- DocumentRepository
- R8 — Evaluation results for degraded runs
- Evaluation tooling
- test_failed_write_removes_partial_file
- Review
- R4 — Freshness check from the repository
- test_a_forbidden_hit_injected_after_the_stage_fails_each_rerank_path
- Way2Australia AI Platform Master Implementation Plan
- open_retrieval / OpenedRetrieval
- test_changed_unanswerable_field_is_a_problem_without_text
- ReleasingLock
- 014 — Retrieval Time Bound Task Reviews
- T3 — `lexical-v1` tokenizer, lexical store and `make index-lexical`
- way2australia_core/__init__.py
- Evaluation result format 2.2
- Scripted
- Review
- 014 — Retrieval Time Bound Design
- R12 — Real runs (user-owned gate)
- stalled_port
- T5 — round 1
- Spec 008 Retrieval Fallback Requirements
- default_lexical_dir
- counting
- counting
- _no_aws_environment
- T6 — round 1

## God Nodes (most connected - your core abstractions)
1. `open_retrieval()` - 144 edges
2. `LocalDocumentRepository` - 130 edges
3. `DenseIndex` - 109 edges
4. `FakeGenerator` - 108 edges
5. `ResolvedAccess` - 107 edges
6. `FallbackRetriever` - 99 edges
7. `RetrievalConfigurationError` - 96 edges
8. `RetrievalResult` - 92 edges
9. `FakeEmbedder` - 86 edges
10. `DenseRetriever` - 85 edges

## Surprising Connections (you probably didn't know these)
- `User decision` --references--> `test_each_forbidden_row_type_is_in_the_lexical_file()`  [INFERRED]
  .kiro/specs/010-multilingual-retrieval/task-reviews.md → packages/rag/tests/evaluation/test_security_eval.py
- `Required-mode tests` --references--> `ensure_live_qdrant()`  [INFERRED]
  .kiro/specs/016-ci-cd/design.md → packages/rag/tests/live_qdrant.py
- `User decision` --references--> `ensure_live_qdrant()`  [INFERRED]
  .kiro/specs/016-ci-cd/task-reviews.md → packages/rag/tests/live_qdrant.py
- `Architecture and security notes` --references--> `AnswerService`  [INFERRED]
  .kiro/specs/015-prompt-v2/review.md → packages/rag/src/way2australia_rag/generation/service.py
- `Acceptance criteria` --references--> `LanguageApplicabilityError`  [INFERRED]
  .kiro/specs/010-multilingual-retrieval/requirements.md → packages/rag/src/way2australia_rag/retrieval/errors.py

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

## Communities (314 total, 76 thin omitted)

### Community 0 - "test_compare.py"
Cohesion: 0.12
Nodes (58): case(), doc(), doc21(), doc22(), ranked(), refusal(), run(), run_cross() (+50 more)

### Community 1 - "test_deadline.py"
Cohesion: 0.10
Nodes (13): default_fake_info(), test_gate_applies_follows_the_generator_identity_only(), BlockingGenerator, _join(), test_a_process_does_not_hang_on_an_abandoned_daemon_thread(), test_abandoned_work_logs_the_class_and_a_late_callback_runs_at_once(), test_an_injected_clock_past_the_cap_does_not_wait_out_the_real_cap(), clock() (+5 more)

### Community 2 - "RetrievalResult"
Cohesion: 0.07
Nodes (38): Acceptance criteria, R7 — Marking degraded results, Review, Design summary, Acceptance criteria, retrieve(), retrieve(), guest_access() (+30 more)

### Community 3 - "DenseIndex"
Cohesion: 0.15
Nodes (23): LexicalRow, build(), dense_fixture(), DroppedClauseIndex, guest(), pub(), retriever(), _shape() (+15 more)

### Community 4 - "test_validate.py"
Cohesion: 0.14
Nodes (31): edit_rows(), edit_suite(), root(), run(), test_active_golden_without_relevant_documents(), test_candidate_ineligible_document_is_not_unknown(), test_candidate_not_suggested(), test_candidate_referenced_by_suite() (+23 more)

### Community 5 - "FakeReranker"
Cohesion: 0.04
Nodes (82): Acceptance criteria, T6 — User-owned real runs and the default index, Verification, Acceptance criteria, 011 — Multilingual Reranking Design, Alternatives / deferred decisions, As-built notes, Components / boundaries (+74 more)

### Community 6 - "test_applicability.py"
Cohesion: 0.07
Nodes (62): 010 — Multilingual Retrieval Design, Applicability builders (R3), Components / boundaries, Continuity command (R10), Data flow, Error and failure behavior, Interfaces / models, Observability (+54 more)

### Community 7 - "test_index.py"
Cohesion: 0.14
Nodes (41): IndexBindingError, bound_index(), client(), failing_client(), fake_info(), http_client(), make_settings(), open_index() (+33 more)

### Community 8 - "test_time_bound.py"
Cohesion: 0.06
Nodes (33): indexed_client(), wait_for(), _forbidden_is_nearest(), _answer_logs(), _assert_no_cap_fallbacks(), _Clock, _document_ids(), GatedEmbedder (+25 more)

### Community 9 - "Factory"
Cohesion: 0.11
Nodes (26): Implementation, access(), memory_client(), MustNotBuild, open_with(), RecordingFactory, retrieval_config(), run() (+18 more)

### Community 10 - "classify_reranker_error"
Cohesion: 0.04
Nodes (44): Cross-task consistency, Implementation, Review, T1 — round 1, T1 — Reranker contract, adapters, errors and config, Verification, prefer(), RerankerInfo (+36 more)

### Community 11 - "load_retrieval_config"
Cohesion: 0.06
Nodes (48): fake_lexical(), Implementation, Review, T3 — round 1, User decision, build_chunker(), build_chunker_from_config(), load_ingestion_config() (+40 more)

### Community 12 - "test_retrieval_eval.py"
Cohesion: 0.09
Nodes (47): deterministic_clock(), equivalence_suite(), test_a_reranker_without_the_flag_or_depth_is_refused(), test_reranking_off_has_null_identity_and_no_rerank_unanswerable_keys(), test_unanswerable_rerank_distributions_are_informational(), basic_suite(), build(), chunks_per_document_dense() (+39 more)

### Community 13 - "compare.py"
Cohesion: 0.10
Nodes (42): Implementation, Review, T7 — round 1, User decision, _changed(), _chunker_text(), compare(), Comparison (+34 more)

### Community 14 - "test_lexical_cli.py"
Cohesion: 0.31
Nodes (14): run(), test_bad_config_exits_2(), test_cased_name_cannot_write_into_the_real_repository(), test_env_dir_into_tracked_directory_is_refused(), test_file_holds_the_identity_and_no_chunk_text_is_printed(), test_missing_config_exits_2(), test_output_option_and_relative_path(), test_output_under_protected_directory_is_refused() (+6 more)

### Community 15 - "test_suite_v2.py"
Cohesion: 0.12
Nodes (33): Implementation, Review, T3 — round 1, User decision, base_reference(), edit_jsonl(), lines(), manifest() (+25 more)

### Community 16 - "LockedEmbedder"
Cohesion: 0.09
Nodes (24): build_log_record(), rerank_label(), Per-request timing (`serving/timing.py`, R14), Implementation, Review, T6 — round 1, User decision, T6 — Readiness, stage timings, log fields and route-level tests (+16 more)

### Community 17 - "AnswerService"
Cohesion: 0.03
Nodes (81): Data flow, Requirements traceability, Implementation, Implementation, Implementation, Review, Review, T1 — round 1 (+73 more)

### Community 18 - "QdrantIndexStore"
Cohesion: 0.08
Nodes (33): IndexSettingsMismatchError, QdrantIndexStore, read_index_settings(), test_index_settings_1_0_upgrades_in_memory(), test_collection_with_1_0_settings_still_binds(), CountingStore, client(), _keyword_indexed() (+25 more)

### Community 19 - "test_retriever.py"
Cohesion: 0.10
Nodes (26): IndexPoint, build_client(), docs(), guest(), make_payload(), make_point(), open_spy(), RaisingEmbedder (+18 more)

### Community 20 - "007 — Hybrid Retrieval Requirements"
Cohesion: 0.06
Nodes (33): D049 Suite public-eval-v2 and the closed v1 reference (Spec 007), suite public-eval-v2, 007 — Hybrid Retrieval Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+25 more)

### Community 21 - "test_validate_knowledge.py"
Cohesion: 0.21
Nodes (27): load(), test_bad_date_fails_loading_naming_document_and_field(), test_guest_policy_agrees_with_access_policy_config(), test_seed_corpus_still_loads(), test_valid_date_loads(), build_repo(), metadata(), problems_for() (+19 more)

### Community 22 - "retrieval/test_access.py"
Cohesion: 0.16
Nodes (15): clean_env(), guest(), payload(), _policy(), test_a_different_policy_changes_both_builders(), test_both_builders_cover_the_same_three_conditions(), test_check_hit_accepts_valid_payload(), test_check_hit_rejects_malformed_payload() (+7 more)

### Community 23 - "BGE-M3 Adapter"
Cohesion: 0.06
Nodes (18): Model Preferences, Agent Skills README, Implementation Checklist, Spec Implementer Skill, task-reviews.md Implementation Block, Design Template, Change Log, Requirements Template (+10 more)

### Community 24 - "day1_baseline.yaml"
Cohesion: 0.05
Nodes (33): Day-1 Usage, document_manifest.jsonl, golden_public.jsonl, Source-of-Truth Policy, chunking, overlap_tokens, strategy, target_tokens (+25 more)

### Community 25 - "Spec 004 ingestion baseline"
Cohesion: 0.08
Nodes (31): HeadingChunker heading v1 2000-char cap, Embedder Protocol, fake and BGE-M3 adapter, IngestionService change detection, LocalDocumentRepository with manifest schema validation, make ingest and config/ingestion.yaml, 17-field PointPayload and UUIDv5 point IDs, QdrantIndexStore with companion settings collection, Heading chunking only synthetic-tested, none of 13 docs has headings (+23 more)

### Community 26 - "GeneratorOutput"
Cohesion: 0.03
Nodes (80): 012 — Grounded Generation Design, Alternatives / deferred decisions, As-built notes, Bedrock adapter, Components / boundaries, Direct Anthropic API generator (2026-11-10 amendment, T5b), Interfaces / models, `make ask` (+72 more)

### Community 27 - "test_suite_v3.py"
Cohesion: 0.12
Nodes (26): Implementation, Review, T1 — round 1, User decision, candidate_row(), candidates(), errors(), manifest() (+18 more)

### Community 28 - "index_factory"
Cohesion: 0.17
Nodes (20): load_production_ingestion_config(), clean_env(), index_factory(), real_factory(), run(), test_bad_top_k_exits_2(), test_cli_has_no_embedder_or_allow_fake_flag(), test_existing_output_exits_2_before_qdrant() (+12 more)

### Community 29 - "Evaluation CLI Tests"
Cohesion: 0.12
Nodes (31): assert_invalid(), document_fields(), make_document(), test_blank_required_text_is_rejected(), test_document_is_immutable(), test_duplicate_lote_languages_are_rejected(), test_effective_window_must_be_ordered(), test_empty_lote_languages_is_rejected() (+23 more)

### Community 30 - "test_ask_cli.py"
Cohesion: 0.06
Nodes (46): Review, T4 — round 1, User decision, CitationValidationError, validate_citations(), add_retrieval_arguments(), output(), ask() (+38 more)

### Community 31 - "typing"
Cohesion: 0.06
Nodes (24): _invalid(), post_answer(), get_health(), HealthResponse, get_request_settings(), get_settings(), Settings, error_response() (+16 more)

### Community 33 - "ModelGuard"
Cohesion: 0.06
Nodes (40): Design summary, `LockedEmbedder` / `LockedReranker` (`serving/locks.py`), `ModelGuard` (`serving/guard.py`), Package / file placement, Dependencies, Goal, Requirements traceability, Implementation (+32 more)

### Community 34 - "010 — Multilingual Retrieval Requirements"
Cohesion: 0.07
Nodes (28): 010 — Multilingual Retrieval Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+20 more)

### Community 35 - "test_lexical_standalone.py"
Cohesion: 0.15
Nodes (21): build_from(), built(), copy_repository(), expected(), first_document_id(), open_it(), remove_document(), repo_at() (+13 more)

### Community 36 - "009 — Chunking Experiments Requirements"
Cohesion: 0.07
Nodes (27): 009 — Chunking Experiments Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+19 more)

### Community 37 - "Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)"
Cohesion: 0.09
Nodes (36): Baseline runner (refuses fake index without --allow-fake; HitRate@k, Recall@k, MRR, p50/p95, min(1,k/N) random expectation), Binding: embedder model ID, revision, vector size, normalization, fake flag and index_version must equal recorded IndexSettings, BM25Retriever(identity, lexical), BM25 statistics (IDF, avg length) computed over every row of a lexical file, build_access_filter (the only filter builder), build_retriever (only place a strategy name becomes a retriever), retrieval_client_factory (Qdrant client with configured timeouts), config/retrieval.yaml (default_strategy hybrid, RRF k 60, depth 50) (+28 more)

### Community 38 - "KnowledgeDocument"
Cohesion: 0.09
Nodes (8): AccessScope, ApprovalStatus, LanguageScope, LifecycleStatus, SourceAuthority, _check_language_code(), KnowledgeDocument, ListRepository

### Community 39 - "ingestion/test_service.py"
Cohesion: 0.16
Nodes (26): IndexedDocument, BoomChunker, doc(), Harness, test_bumped_document_version_updates(), test_changed_body_updates(), test_changed_metadata_field_updates(), test_chunk_shrink_leaves_no_orphan() (+18 more)

### Community 40 - "test_legacy_baseline_snapshot.py"
Cohesion: 0.13
Nodes (15): clean_env(), _Factory, _FixedDatetime, _record_opens(), note(), wrap_func(), inner(), wrap_method() (+7 more)

### Community 41 - "Spec 006 evaluation framework"
Cohesion: 0.10
Nodes (29): 006-candidates.jsonl with 7 suggested rows, make eval-compare, make eval-retrieval, make eval-security hard gate, result 2.2 and served-strategy eval-compare, eval-security five paths, governed suite loader and schemas, make validate-evaluation (+21 more)

### Community 42 - "ingestion/cli.py"
Cohesion: 0.13
Nodes (18): Implementation, Review, T3 — round 2, User decision, chunk_token_cap(), chunker_identity(), chunker_identity_for_run(), chunker_params_from_spec() (+10 more)

### Community 43 - "Workflow Reviewer"
Cohesion: 0.07
Nodes (25): Considered and rejected, Evidence, F1 — <title> [waste | quality risk | process slip] (confidence: high/medium/low), Findings, New features and tools (official sources, since <date>), Not measurable here, P1 — <title> (addresses F#; expected saving: ...), Proposals (+17 more)

### Community 44 - "LocalDocumentRepository"
Cohesion: 0.10
Nodes (57): LocalDocumentRepository, build(), guest_access(), new_base(), real_queries(), run_gate(), security_result(), seed_repository() (+49 more)

### Community 45 - "008 — Retrieval Fallback Requirements"
Cohesion: 0.14
Nodes (15): 008 — Retrieval Fallback Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Spec 008 taken ahead of roadmap 7 (chunking), Decisions resolved before drafting, Definition of Done (+7 more)

### Community 46 - "open_retrieval"
Cohesion: 0.03
Nodes (99): _check_lexical(), Closed by Spec 013 (moved 2026-11-27, T9), Decisions D056-D062, Spec 008 Retrieval Fallback Design, Interfaces / models, Phase 2 compatibility / migration, R3 — Standalone lexical open (`identity.py`, `lexical/store.py`), R4 — Freshness from the repository (`lexical/freshness.py`) (+91 more)

### Community 47 - "014 — Retrieval Time Bound Requirements"
Cohesion: 0.05
Nodes (40): 014 — Retrieval Time Bound Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+32 more)

### Community 48 - "Ingestion (Phase 1 baseline, Spec 004)"
Cohesion: 0.06
Nodes (39): AccessContext(role, tenant_id) with blank tenant refused, Future agent folders intentionally not created, apps/api (FastAPI application layer), apps/web (Next.js/TypeScript frontend: recruiter assistant, RAG Lab, engineering views), BgeM3Embedder (optional bge-m3 extra, dense only), core/access.py (Role, frozen AccessContext), D025-D030, D032 ingestion decisions, DocumentRepository Protocol (get_document, list_documents) (+31 more)

### Community 49 - "Stable command surface (target interface; implemented targets listed)"
Cohesion: 0.09
Nodes (27): optional bge-m3 extra (sentence-transformers, PyTorch), D048 graphify tooling, make experiment CONFIG=... (target; records git commit, release, suite, chunker, embedder, strategy, metrics, latency), make format, Knowledge graph graphify (D048), /graphify . --update (user, once per spec after merge), graphify query / path / explain, graphify update . (+19 more)

### Community 50 - "re"
Cohesion: 0.09
Nodes (6): test_chillu_pairs_tokenize_the_same_inside_and_at_end(), test_golden_file_is_the_source_of_the_pins(), test_golden_queries_pin_exact_tokens(), test_module_has_no_language_code_literal(), test_nfd_equals_nfc(), test_v2_matches_v1_without_listed_sequences()

### Community 51 - "HeadingChunker"
Cohesion: 0.06
Nodes (65): HeadingChunker, _is_word_char(), slugify(), EligibilityPolicy, list_eligible_documents(), assert_matches_snapshot(), assert_recursive_chunks_whitespace_fidelity(), assert_structure_chunks_whitespace_fidelity() (+57 more)

### Community 52 - "retrieval_eval.py"
Cohesion: 0.04
Nodes (63): Implementation, Implementation, Review, Review, Review, T2 — round 1, T6 — round 1, T6 — round 2 (+55 more)

### Community 53 - "test_generation_eval.py"
Cohesion: 0.04
Nodes (66): Alternatives / deferred decisions, Review, Review, AccessContext, test_blank_tenant_refused(), test_empty_tenant_refused(), test_no_language_or_scope_fields(), test_roles_match_policy_file() (+58 more)

### Community 54 - "collections_abc"
Cohesion: 0.04
Nodes (43): Acceptance criteria, build_security_index(), _canary_points(), _forbidden_payload(), forbidden_variant(), _lexical_forbidden_entries(), _lexical_non_applicable_entries(), _non_applicable_payload() (+35 more)

### Community 55 - "ingestion/errors.py"
Cohesion: 0.05
Nodes (25): BgeM3Embedder, _group_installed(), EmbedderInfo, OptionalDependencyError, group_installed(), test_constructing_does_not_load_the_model(), test_device_none_before_load_and_recorded_after(), test_missing_group_at_load_raises_optional_dependency_error() (+17 more)

### Community 56 - "DECISIONS.md architecture decision log"
Cohesion: 0.10
Nodes (30): Evaluation Suite includes goldens, refusal, multilingual, security, regression, Finalized stack: Python/FastAPI, Next.js, Qdrant, SQLite FTS5, BGE-M3, Bedrock, Langfuse, CloudWatch, Terraform ap-south-1, GitHub Actions, agent-skills sync, D001 Python-first backend, D002 RAG as reusable internal package, D003 Knowledge outside RAG package, D005 Documents are truth; chunks are derived, D007 Public-only Phase 1 (+22 more)

### Community 57 - "FakeTokenizer"
Cohesion: 0.03
Nodes (130): 009 — Chunking Experiments Design, Alternatives / deferred decisions, As-built notes, Carry-over clean-ups (R11), Chunker identity, settings and configuration (R5), Components / boundaries, Cross-index comparison (R8), Data flow (+122 more)

### Community 58 - "MonkeyPatch"
Cohesion: 0.10
Nodes (17): build_security_repository(), _fixture_files(), copy_fixtures(), _lexical_work_dir(), wrapper(), SpyIndex, strip_forbidden_terms(), test_cli_harness_error_exits_two_and_writes_nothing() (+9 more)

### Community 59 - "ingestion.yaml"
Cohesion: 0.10
Nodes (19): chunker, context_prefix, name, overlap_tokens, target_tokens, version, embedder, batch_size (+11 more)

### Community 60 - "Evaluation Phase 1 framework (Spec 006)"
Cohesion: 0.06
Nodes (37): D042-D047, D053, D054 evaluation decisions, Evaluation assets never written by evaluation code (C6); candidates suggested and human-activated, Ingestion eligibility is the only guard against synthetic/unapproved documents; poisoned_public_document is not an authorization case, Evaluation isolation and gates, models.py, suite.py (tolerant typed cases, read-only load_suite), retrieval_eval.py, slices.py, sections.py, schemas.py, validate.py (referencing registry, validate-evaluation checks), Section-level keys <document_id>#<section_id> (+29 more)

### Community 61 - "pytest"
Cohesion: 0.05
Nodes (92): Implementation, Implementation, rendered_prompt(), _config(), _fake_sdk(), factory(), _generator(), _key() (+84 more)

### Community 62 - "generation_eval.py"
Cohesion: 0.09
Nodes (34): Generation-side security rows (R6), Review, _actual_cost_usd(), _aggregate_metrics(), _case_kind(), _cited_document_ids(), CostEstimate, default_generation_output_path() (+26 more)

### Community 63 - "Requirements traceability"
Cohesion: 0.07
Nodes (30): AnswerContract, AnswerRequest, PublicCitation, PublicEvidence, PublicReason, PublicStatus, to_contract(), Slot (+22 more)

### Community 64 - "EvaluationConfigurationError"
Cohesion: 0.08
Nodes (24): Review, EvaluationConfigurationError, EvaluationError, active_registry_languages(), aggregate(), _mean(), slice_by(), source_authority_key() (+16 more)

### Community 65 - "transcript_metrics.py"
Cohesion: 0.14
Nodes (14): analyse(), category(), command_kinds(), executed_parts(), executed_text(), expand(), main(), parse_time() (+6 more)

### Community 66 - "make eval-retrieval"
Cohesion: 0.12
Nodes (17): --allow-fake (plumbing only, never a recorded baseline), make retrieval-baseline (legacy, frozen Spec 005 producer), BASELINE_ARGS (--embedder, --allow-fake, --top-k, --suite, --release, --output, --config), Baseline metrics HitRate@5, random expectation min(1,5/N), Recall@5, MRR, p50/p95 latency, experiments/results/retrieval-baseline-<index_version>-<UTC>.json, never overwritten, D036 binding rules, D053 result 2.1, eval-retrieval exit 0 or 2 (+9 more)

### Community 67 - "evaluation/validate.py"
Cohesion: 0.14
Nodes (18): Review, _candidate_rules(), problem(), _describe(), _document_ids(), collect(), _document_problems(), EvaluationProblem (+10 more)

### Community 68 - "test_manifest_validation.py"
Cohesion: 0.25
Nodes (19): metadata(), record(), run(), test_duplicate_document_id_rejected(), test_duplicate_document_version_rejected(), test_frontmatter_errors(), test_frontmatter_missing_required_field(), test_frontmatter_parsing_keeps_dates_as_strings() (+11 more)

### Community 69 - "with"
Cohesion: 0.05
Nodes (41): concurrency, cancel-in-progress, group, env, HF_HUB_OFFLINE, TRANSFORMERS_OFFLINE, UV_CACHE_DIR, UV_PYTHON_INSTALL_DIR (+33 more)

### Community 70 - "embedder"
Cohesion: 0.11
Nodes (17): chunker, context_prefix, name, overlap_tokens, target_tokens, version, embedder, batch_size (+9 more)

### Community 71 - "Phase 1 RAG query pipeline"
Cohesion: 0.12
Nodes (16): Authorization model (guest/public), Small documents and chunking strategy, Citation strategy (backend-owned validation), FAQ-aware retrieval experiment, Graceful degradation, Hybrid retrieval (dense + BM25 + RRF), Production knowledge corpus, Poisoned public document fixture (+8 more)

### Community 72 - "test_lexical_build.py"
Cohesion: 0.11
Nodes (32): versions(), build_production(), identity(), ingest_dense(), open_lexical(), payload(), repository(), rewrite_settings() (+24 more)

### Community 73 - "asyncio"
Cohesion: 0.17
Nodes (19): run_sync(), _copy_seed(), seed_repository(), test_documents_outside_approved_roots_are_never_loaded(), test_get_document_by_id_and_version(), test_get_document_missing_raises_not_found(), test_invalid_document_fails_load_without_leaking_paths(), test_invalid_schema_raises_repository_error() (+11 more)

### Community 74 - "_generation"
Cohesion: 0.06
Nodes (47): 015 — Prompt v2 Design, Alternatives / deferred decisions, As-built notes, Data flow, Error and failure behavior, Observability, Phase 2 compatibility / migration, Requirement wording amended (approved 2026-12-08) (+39 more)

### Community 75 - "Evaluation Suite (public-eval-v1)"
Cohesion: 0.15
Nodes (12): Atomic publish and rollback, Phase 2 audit trail, Controlled document-change workflow (Release Candidate), Evaluation governance states, Evaluation slices, Evaluation Suite (public-eval-v1), Generation metrics, Evaluation impact detection (+4 more)

### Community 76 - "test_rerank_eval.py"
Cohesion: 0.10
Nodes (36): Implementation, T3 — round 1, User decision (2026-11-05), NotComparableError, doc23(), _FieldSpy, go(), multi_chunk() (+28 more)

### Community 77 - "test_baseline.py"
Cohesion: 0.10
Nodes (24): case(), clean_env(), cli_run(), DeviceStub, _git(), run(), seeded(), setup() (+16 more)

### Community 78 - "embedder"
Cohesion: 0.14
Nodes (13): chunker, max_chunk_chars, name, version, embedder, batch_size, fake_vector_size, model_id (+5 more)

### Community 79 - "repositories/__init__.py"
Cohesion: 0.05
Nodes (32): DocumentQuery, DocumentNotFoundError, DocumentRepositoryError, DocumentValidationError, DuplicateDocumentError, ManifestValidationError, split_frontmatter(), _StringDateLoader (+24 more)

### Community 80 - "pytest"
Cohesion: 0.10
Nodes (43): Test changes (T3/T5b null-default assertions changed; each listed), build_generator(), _check_cross_files(), _error_fields(), EstimateConfig, EvidenceOnlyConfig, LanguagesConfig, load_generation_config() (+35 more)

### Community 81 - "test_verify_budget_hook.py"
Cohesion: 0.07
Nodes (7): hook_env(), _load_hook_module(), _run_settings_hook(), TestAgentAndBudget, TestRepoRoot, TestRunsBudgetedMake, TestSettingsHookCommand

### Community 82 - "retrieval.yaml"
Cohesion: 0.07
Nodes (28): default_strategy, fusion, candidate_depth, k, method, weights, lexical, tokenizer (+20 more)

### Community 83 - "test_breaker.py"
Cohesion: 0.06
Nodes (50): Design summary, Package / file placement, Notes for the next spec, Requirements traceability, Dependencies, Dependencies, Implementation, Circuit breaker (R4) (+42 more)

### Community 84 - "live_suite_rows"
Cohesion: 0.12
Nodes (19): live_suite_rows(), test_every_v3_query_letter_matches_script_fixture(), test_g062_is_latin_only(), test_non_letters_add_no_script(), test_representative_v3_queries(), test_virama_and_vowel_sign_add_no_script(), golden_count(), suite_with_statuses() (+11 more)

### Community 85 - "FallbackReason"
Cohesion: 0.04
Nodes (68): Components / boundaries, R10 — `eval-compare` identity rules (`compare.py`), R11 — Security gate (`security_index.py`, `security_eval.py`), R12 — Docker test, R1 — Suite v2, R4 — `make index-lexical` (`lexical/cli.py`), R4/R5 — Lexical store (`lexical/store.py`, `lexical/build.py`), R8 — Strategy and config (`retrieval/strategy.py`, `config/retrieval.yaml`) (+60 more)

### Community 86 - "rerank"
Cohesion: 0.09
Nodes (22): default_strategy, fusion, candidate_depth, k, method, weights, lexical, tokenizer (+14 more)

### Community 87 - "Backend stack"
Cohesion: 0.09
Nodes (23): Lexical file is a derived artifact, one per collection, bound by identity and chunk digest, Source documents are truth; chunks, embeddings, sparse entries, Qdrant points and preview indexes are derived artifacts, Backend stack, Derived retrieval index in Qdrant, FastAPI, httpx, jsonschema, Relational metadata/workflow/audit database (+15 more)

### Community 88 - "embedder"
Cohesion: 0.14
Nodes (13): chunker, max_chunk_chars, name, version, embedder, batch_size, fake_vector_size, model_id (+5 more)

### Community 89 - "roles"
Cohesion: 0.12
Nodes (16): allowed_scopes, current_release, default_role, implemented_roles, allowed_scopes, allowed_scopes, roles, admin (+8 more)

### Community 90 - "SQLite FTS5"
Cohesion: 0.11
Nodes (20): Local multilingual BGE reranker, BM25 via FTS5 bm25(), Derived local lexical file per collection, Device not pinned, recorded in results (D038), Embeddings, Deterministic fake embedder, Fusion, Lexical store (+12 more)

### Community 91 - "Factory"
Cohesion: 0.18
Nodes (23): _advice_ok(), clean_env(), Factory, indexed(), retrieve(), test_bad_args_exit_2_without_client(), test_bad_config_exit_2_without_client(), test_empty_tenant_exits_2_for_both_clis() (+15 more)

### Community 92 - "Roadmap 13 - Graceful degradation"
Cohesion: 0.32
Nodes (8): Deferred serving concerns (circuit breaker, startup policy, Qdrant 5xx D062), Deduplication, context budgeting, evidence ordering, Dense to BM25 degradation, Roadmap 9 - Reranking + context building, Roadmap 13 - Graceful degradation, Qdrant failure to SQLite FTS5, Reranker failure to hybrid results, Spec 008 early delivery (D056)

### Community 93 - "Repository Structure"
Cohesion: 0.25
Nodes (9): apps/api, apps/web, CloudWatch, Future multimodal mock-test evaluation, Langfuse tracing, packages/core, packages/observability, packages/rag (+1 more)

### Community 94 - "test_cli_unchanged.py"
Cohesion: 0.10
Nodes (21): _ask(), _check_document(), clean_env(), _Declared, _declared(), _declared_row_key(), _Diff, _diffs() (+13 more)

### Community 95 - "AnswerHandling"
Cohesion: 0.17
Nodes (22): Interfaces / models, Requirements traceability, T2 — Prompt `answer` v2 and `handling`, Verification, judge(), AnswerHandling, _case(), _citation() (+14 more)

### Community 96 - "Round 1 — 2026-11-04"
Cohesion: 0.09
Nodes (19): Verification run, 010 — Multilingual Retrieval: Retrospective Review, Deviations from the approved plan, Documentation reconciled, Final handoff, Findings, Patterns in `task-reviews.md`, Protected-data check (+11 more)

### Community 97 - "Phase 2 - Knowledge Operations"
Cohesion: 0.15
Nodes (17): Admin content management, Agent capabilities only where they solve a real product problem, Audit trail, Basic analytics, Candidate evaluation, Change impact analysis, Content hashing, Evaluation Governance (keep/modify/deprecate/replace) (+9 more)

### Community 98 - "CURRENT_STATE.md current state document"
Cohesion: 0.09
Nodes (40): RetrievalUnavailableError and availability classification, CURRENT_STATE.md current state document, Phase 2 Knowledge Release workflow designed not implemented, Public/guest retrieval only in Phase 1; English + Malayalam, Known issue: Qdrant and Hugging Face 5xx not fallback-eligible, Known issue: verify_fresh asyncio.run in event loop, Known issue: Qdrant client lifecycle leak on failed open, Known issue: freshness check rereads every document (+32 more)

### Community 99 - "healthcheck"
Cohesion: 0.13
Nodes (14): interval, retries, start_period, test, timeout, container_name, healthcheck, image (+6 more)

### Community 101 - "ensure_live_qdrant"
Cohesion: 0.07
Nodes (17): T1 — Required-Qdrant mode, Verification, live_client(), live_client(), ensure_live_qdrant(), qdrant_required(), stalled_port(), live_client() (+9 more)

### Community 102 - "TestControls"
Cohesion: 0.09
Nodes (11): As-built notes, Implementation, Review, _problems_after(), TestControls, mut(), mut(), mut() (+3 more)

### Community 103 - "test_serving_startup.py"
Cohesion: 0.10
Nodes (32): lifespan(), create_app(), ClientFactory, CountingClient, CountingEmbedder, CountingGenerator, CountingReranker, fake_settings() (+24 more)

### Community 104 - "Task-gated agent workflow loop"
Cohesion: 0.14
Nodes (12): graphify skill pointer, spec/NNN branch and Spec-Task trailers, spec-implementer skill (one task per run), spec-orchestrator skill, spec-planner skill, spec-reviewer retrospective skill, Task-gated agent workflow loop, task-reviewer skill (read-only) (+4 more)

### Community 106 - "Engineering Conventions"
Cohesion: 0.14
Nodes (13): Authorization metadata (access_scope, owner_user_id, tenant_id), Engineering Conventions, IDs and versions conventions, Knowledge files with provenance, Language metadata (content_language, lote_languages), Logging and tracing hygiene, Domain naming terms, Prompts as versioned assets (+5 more)

### Community 107 - "answer.py"
Cohesion: 0.13
Nodes (7): BodySizeMiddleware, replay(), fake_headers(), RequestIdMiddleware, chunks(), Review, settings()

### Community 108 - "Development Workflow"
Cohesion: 0.21
Nodes (12): Branching and commits (spec/NNN, Spec-Task trailer), Development Workflow, Multi-agent handoff, Implementation rule: BLOCKED spec issue, Phase discipline, Protected source-of-truth data, Required spec-reviewer retrospective, Agent skills (orchestrator, planner, implementer, task-reviewer, spec-reviewer) (+4 more)

### Community 109 - "FakeEmbedder"
Cohesion: 0.10
Nodes (13): FakeEmbedder, __init__(), test_conforms_to_protocol(), test_declared_vector_size(), test_default_size_is_64(), test_fake_device_is_none(), test_info_reports_fake_identity(), test_invalid_vector_size_rejected() (+5 more)

### Community 110 - "read_result"
Cohesion: 0.11
Nodes (17): Implementation, Review, T5 — round 1, User decision, _build_run(), default_output_path(), _mixed(), _num() (+9 more)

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
Cohesion: 0.17
Nodes (12): test_fusion_module_has_no_authorization_or_io_surface(), InMemoryDocumentRepository, make_document(), test_document_query_has_no_filesystem_concepts(), test_document_query_is_immutable(), test_get_document_missing_raises_not_found(), test_get_document_returns_latest_or_requested_version(), test_in_memory_repository_satisfies_protocol() (+4 more)

### Community 116 - "Roadmap 7 - Chunking experiments"
Cohesion: 0.20
Nodes (12): English, Malayalam and mixed queries, FAQ-aware retrieval/indexing, Roadmap 7 - Chunking experiments, Roadmap 8 - Multilingual retrieval, Language applicability handling, Parent-heading context and order-independent section_ids, Recursive chunking baseline, Optional semantic chunking (+4 more)

### Community 117 - "test_strategy_eval.py"
Cohesion: 0.10
Nodes (30): User decision, build_lexical(), eval_world(), lexical_env(), make_world(), production_chunker(), retrieve(), retrieve_world() (+22 more)

### Community 118 - "AWS target"
Cohesion: 0.08
Nodes (30): Roadmap 11 - Observability, Langfuse traces, Stage latency, model/tokens/cost, release/config IDs, Full agent orchestration (avoided), Intentionally avoided choices, AWS target, Bedrock Agents / AgentCore for Phase 1 (avoided), Bedrock Knowledge Bases as core RAG (avoided) (+22 more)

### Community 119 - "RetrievalConfigurationError"
Cohesion: 0.13
Nodes (14): check_top_k(), resolve_retrieval_args(), ResolvedRetrievalArgs, RetrievalConfigurationError, test_build_retriever_maps_each_strategy(), test_good_config_loads(), test_invalid_config_is_refused_naming_the_field(), test_lexical_strategies_need_the_lexical_index() (+6 more)

### Community 120 - "check_hit (fail-closed re-check)"
Cohesion: 0.18
Nodes (10): content-hash-v1 (sole change-detection signal), LocalDocumentRepository, Document manifest and JSON Schema validation, make validate-knowledge, persona_scope spec defect (F2), BgeM3Embedder (optional extra, pinned revision), Embedder Protocol and FakeEmbedder, HeadingChunker and slugify rule (+2 more)

### Community 121 - "Knowledge Schema and Metadata"
Cohesion: 0.20
Nodes (8): Adding a New Language Guide, language_registry.json, Public Assistant Content Boundaries, access_scope, content_language, Knowledge Schema and Metadata, language_scope, lote_languages

### Community 122 - "Components / boundaries"
Cohesion: 0.08
Nodes (24): 013 — HTTP Route and Serving Policy Design, Alternatives / deferred decisions, Components / boundaries, `config/serving.yaml` (schema 1.0), Data flow, Error and failure behavior, Hard generation cap and budget (R6), Logging (R13) (+16 more)

### Community 123 - "015 — Prompt v2 Requirements"
Cohesion: 0.07
Nodes (27): 015 — Prompt v2 Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+19 more)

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

### Community 132 - "argparse"
Cohesion: 0.13
Nodes (17): Implementation, Review, T3 — round 1, User decision, apply_pricing_overrides(), add_prompt_version_argument(), prompt_version(), test_parser_extends_the_retrieval_options_without_role_scope_or_tenant() (+9 more)

### Community 133 - "EligibilityPolicy / GUEST_PUBLIC_POLICY"
Cohesion: 0.29
Nodes (7): EligibilityPolicy / GUEST_PUBLIC_POLICY, Security fixtures (valid but ineligible), config/ingestion.yaml and RuntimeSettings, Ingestion pipeline (target vs current state diff), AccessContext and Role (core), resolve_access / ResolvedAccess, W2A_TENANT_ID server tenant setting

### Community 134 - "Product Context"
Cohesion: 0.25
Nodes (8): Phase 2 basic analytics, Assistant behavior rules, Product Context, English and Malayalam language scope, Future personas, Phase 1 guest-only scope, Way2Australia AI product, Source-of-truth priorities

### Community 135 - "strategy.py"
Cohesion: 0.04
Nodes (46): R7 — Fusion and `HybridRetriever` (`retrieval/fusion.py`, `hybrid.py`), Implementation, Implementation, Implementation, Review, Review, T5 — round 1, T5 — round 2 (+38 more)

### Community 136 - "verify_budget.py"
Cohesion: 0.07
Nodes (25): _assistant(), test_api_request_rows_are_not_counted_twice(), test_command_kinds(), _user_error(), is_non_code(), main(), _repo_root(), search_targets() (+17 more)

### Community 137 - "DroppedClauseLexical"
Cohesion: 0.12
Nodes (6): _DefectiveStage, DroppedClauseLexical, DroppedLoteClauseLexical, test_the_post_rerank_applicability_recheck_fails_closed_with_a_lote(), defective(), defective()

### Community 138 - "NAATI CCL test format, scoring and results"
Cohesion: 0.39
Nodes (8): NAATI CCL test format, scoring and results, NAATI CCL test, Deduction-based assessment, Begin interpreting within five seconds of chime, NAATI, CCL is not professional interpreter certification, Pass requirement 63/90 overall and 29/45 per dialogue, Results within 4-6 weeks

### Community 139 - "yaml"
Cohesion: 0.14
Nodes (13): _block(), _language_display_names(), test_answer_v1_hash_matches_registry_and_constant(), test_answer_v2_hash_matches_registry_and_constant(), test_answer_v2_messages_equal_v1_texts(), test_answer_v2_system_text_language_clauses_and_no_language_name(), test_edited_file_without_registry_update_fails(), test_messages_yaml_has_en_and_ml() (+5 more)

### Community 140 - "Roadmap 10 - Grounded generation + citations"
Cohesion: 0.13
Nodes (15): Answerability and insufficient-evidence response, Authorization regression and staff canary, Docker, Terraform, EC2, ECR, CloudWatch, IAM, Bedrock, Bedrock Runtime (roadmap), BGE-M3 (roadmap), Citation manipulation tests and input/cost limits, Backend-owned citation validation, Roadmap 4 - Dense retrieval baseline (+7 more)

### Community 141 - "Evaluation Package (evaluation/)"
Cohesion: 0.38
Nodes (6): Evaluation Candidates File, Evaluation Package (evaluation/), Evaluation Suite and Case-type Schemas, validate-evaluation, T2 Schemas and validate-evaluation, T7 Candidates

### Community 142 - "eval-retrieval"
Cohesion: 0.29
Nodes (7): eval-retrieval, Retrieval Result Document 2.0, Section-level Metrics, Slices and small_sample, Unanswerable Reporting, T3 Retrieval Runner, T4 Unanswerable Reporting

### Community 143 - "Target RAG query flow (User -> FastAPI -> validation -> AccessContext -> LanguageContext -> retrieval -> RRF -> reranker -> context builder -> answerability -> prompt -> Bedrock -> citation validation)"
Cohesion: 0.11
Nodes (24): Answerability / insufficient-evidence decision, Authorization applied inside each retriever before fusion, never after RRF, reranking or generation, Authorization filter is part of the Qdrant query so unauthorized points never leave the store, Amazon Bedrock generation, check_hit (fail-closed re-check, second line of defense), Citation validation, Context builder (planned), D035 Future fallbacks must take the same ResolvedAccess and call check_hit (+16 more)

### Community 144 - "Phase 0 - Project bootstrap"
Cohesion: 0.29
Nodes (7): AGENTS.md, Claude adapter, Initial specs, Phase 0 - Project bootstrap, Project context files, SDD workflow (Spec 003 task-gated agent workflow), Stable command interface

### Community 145 - "Vocabulary, flashcards and free access"
Cohesion: 0.29
Nodes (6): Vocabulary, flashcards and free access, Spaced-repetition flashcards, Free access allowance, 12 subject domains plus General vocabulary, Approved public learning samples, Sample neighbour-greeting dialogue

### Community 146 - "make retrieve"
Cohesion: 0.10
Nodes (22): results.py, compare.py (reads 1.0, 2.0, 2.1; quality gate; identity refusals), make retrieve, D061 fallback marking, eval-compare exit 0 pass, 1 gate failure, 2 refusal, WARNING flipped hit->miss / miss->hit lines (<case_id> v<case_version>), Gate: fail if more than 1 fewer hit cases or MRR drop above 1/n, Fallback path latency marked 'includes failed dense attempt' (informational), Not-comparable refusals (suite, case sets, top_k, fake, collection, index_version, embedder, lexical index, mixed served strategies) (+14 more)

### Community 147 - "Evaluation Framework Goal"
Cohesion: 0.33
Nodes (6): 006 Evaluation Framework Design, Decision Brief Q1-Q10, 006 Evaluation Framework Requirements, Evaluation Framework Goal, 006 Spec Retrospective Review, Retrospective Round 1 PASS

### Community 148 - "Versioning and Releases"
Cohesion: 0.33
Nodes (5): Evaluation case_id and case_version, Versioning and Releases, document_id and document_version, Phase 2 Knowledge Release Candidates, Release seed-v1

### Community 149 - "test_cli_config.py"
Cohesion: 0.11
Nodes (22): manifest_document_count(), clean_env(), _factory(), _run(), test_builds_exactly_one_embedder_per_run(), test_collection_base_comes_from_environment(), test_config_refuses_missing_or_floating_revision(), test_config_refuses_unknown_field_and_missing_file() (+14 more)

### Community 150 - "pathlib"
Cohesion: 0.09
Nodes (4): bge_tokenizer_fixture(), test_clis_load_recursive_config(), test_schema_1_0_still_loads_heading(), test_schema_1_1_loads_recursive_arm()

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

### Community 155 - "DenseIndex"
Cohesion: 0.04
Nodes (82): Closed known issues and findings (moved 2026-11-07), Current goal as of 2026-11-07 (before the split), Former "Not yet implemented" entry (done), History, Implementation detail by spec (as merged), Next-step log (done items, as of 2026-11-07), One-off: user-owned pre-merge check for Spec 004 (done 2026-10-17), Spec 002 decisions made before approval (+74 more)

### Community 156 - "Spec 012 — task reviews"
Cohesion: 0.04
Nodes (49): A. Result-file checks (agent, from the files), Approved thresholds and choice rule (user, 2026-11-13, verbatim), B. Refusal breakdown (status, reason, sub_reason), C. Deadline: generation 32 s against `deadline_s: 30`, Commands as run by the user (2026-11-13, on `a0869a5`, clean tree), Commands as run (correction), Cost estimate (cost guard's own logic, no network), D-A smoke-test findings so far (user-run, 2026-11-07; results to follow) (+41 more)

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

### Community 161 - "test_schemas.py"
Cohesion: 0.16
Nodes (7): load_schemas(), test_existing_schema_is_referenced_not_copied(), test_missing_schema_is_configuration_error(), test_per_type_required_field_enforced(), test_schema_files_are_valid_draft_2020_12(), test_valid_rows_pass(), test_answer_v2_schema_requires_all_four_keys_and_rejects_extras()

### Community 167 - "Frontend stack"
Cohesion: 0.67
Nodes (3): Frontend stack, Next.js, TypeScript

### Community 168 - "StackHolder"
Cohesion: 0.06
Nodes (33): Cross-task consistency, Implementation, Review, T5 — round 1, User decision, T5 — Serving package: config, locks, stack holder, re-open, readiness model, Verification, As-built notes (+25 more)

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
Cohesion: 0.11
Nodes (31): open_client(), post(), RaisingGenerator, test_422_does_not_echo_a_sentinel_query(), test_a_body_within_the_limit_is_replayed(), test_active_lote_is_accepted(), test_answer_log_line_fields(), test_answer_status_codes_per_status() (+23 more)

### Community 191 - "write"
Cohesion: 0.24
Nodes (13): compare_continuity(), _fmt_key(), _load_raw(), main(), write(), _base(), test_committed_fixtures_equal(), test_differing_hit_exits_one() (+5 more)

### Community 192 - "security_eval.py"
Cohesion: 0.04
Nodes (79): Implementation, Review, T8 — round 1, User decision, T10 — Documentation, decisions and hand-off, Verification, Package / file placement, R2 — Qdrant timeouts (`qdrant_client.py`, `config/retrieval.yaml`) (+71 more)

### Community 193 - "016 — CI/CD Requirements"
Cohesion: 0.07
Nodes (26): 016 — CI/CD Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+18 more)

### Community 194 - "client_at"
Cohesion: 0.12
Nodes (13): _RealStubReranker, test_eval_cli_open_time_fallback_with_rerank_records_the_candidate_depth(), reranker_factory(), _open(), test_open_retrieval_passes_the_breaker_to_every_fallback(), client_at(), factory(), closed_port() (+5 more)

### Community 196 - "test_content_hash.py"
Cohesion: 0.12
Nodes (22): canonical_json(), _canonical_value(), _canonical_value_mapping(), compute_body_sha256(), compute_content_hash(), normalize_body(), sha256_hex(), _copy_seed() (+14 more)

### Community 197 - "test_stack.py"
Cohesion: 0.05
Nodes (55): factory(), _stack_factory(), factory(), open_serving_stack(), ServingInputs, open_holder(), test_a_keep_warm_failure_is_logged_by_class_and_readiness_is_unchanged(), embed_query() (+47 more)

### Community 198 - "make ingest"
Cohesion: 0.10
Nodes (21): docker compose up -d / down (local Qdrant), Environment: QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION_BASE, W2A_TENANT_ID, Fake embedder needs throwaway QDRANT_COLLECTION_BASE, make index-lexical, make ingest, INGEST_ARGS (--embedder {bge_m3,fake}, --config), ingest exit codes 0 success, 1 document failed, 2 refusal, Ingest summary lines (index:, added/updated/unchanged/deleted, ERROR lines) (+13 more)

### Community 199 - "FakeGenerator"
Cohesion: 0.04
Nodes (65): BlockingGenerator, internal(), test_citation_and_evidence_are_copied_field_by_field(), test_every_internal_member_has_a_public_mapping(), test_reason_mapping(), test_status_mapping(), Implementation, Review (+57 more)

### Community 201 - "Review"
Cohesion: 0.06
Nodes (29): Implementation, Review, T9 — round 1, User decision, Implementation, Implementation, Implementation, Implementation (+21 more)

### Community 202 - "LoadedSuite"
Cohesion: 0.12
Nodes (13): active_unanswerable_cases(), select_cases(), _issued_id(), select_security_cases(), DatasetType, LoadedSuite, SuiteManifest, active_golden_cases() (+5 more)

### Community 203 - "test_opening_lifecycle.py"
Cohesion: 0.10
Nodes (20): ingest(), CountingClient, CountingReranker, Factory, ingested(), lexical_closes(), open_with(), RerankerFactory (+12 more)

### Community 205 - "013 — HTTP Route and Serving Policy Requirements"
Cohesion: 0.06
Nodes (34): 013 — HTTP Route and Serving Policy Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+26 more)

### Community 206 - "test_goldens.py"
Cohesion: 0.14
Nodes (14): CaseStatus, DatasetRef, declared_release_id(), load_golden_cases(), load_suite(), SuiteRef, test_declared_release(), test_filtering_in_temporary_suite() (+6 more)

### Community 207 - "Retrieval fallback (Spec 008, D056-D062)"
Cohesion: 0.08
Nodes (35): bm25 builds no embedder and no Qdrant client, classify_model_error, classify_qdrant_error, D056-D062 fallback decisions, D057 Fallback eligibility classification, D058 Fallback policy per query, D061 Marking and evaluation of fallback, D062 5xx not eligible (+27 more)

### Community 208 - "test_eligibility.py"
Cohesion: 0.17
Nodes (16): eligible_ids(), IgnoresQueryRepository, make_document(), test_active_approved_public_document_is_eligible(), test_language_filter_narrows_eligible_documents_only(), test_language_metadata_does_not_broaden_access(), test_local_repository_applies_the_policy_query(), test_non_active_lifecycle_is_excluded() (+8 more)

### Community 209 - "Spec 005 dense retrieval baseline"
Cohesion: 0.13
Nodes (20): AccessContext, Role, W2A_TENANT_ID, make retrieval-baseline legacy frozen, EligibilityPolicy for guest/public, BGE-M3 device mps not pinned (D038), Spec 005 retrospective findings F3-F5, Next step 2: real BGE-M3 baseline committed, experiments/results/retrieval-baseline-idx-v1-20261023T063534Z.json real BGE-M3 baseline, Spec 005 dense retrieval baseline (+12 more)

### Community 210 - "Spec 005 dense retrieval baseline"
Cohesion: 0.09
Nodes (31): DenseIndex, build_access_filter, check_hit, DenseRetriever, FallbackRetriever and open_retrieval wiring (merged 1107b67), make retrieve guest/public CLI, Strategy Protocol, BM25Retriever, rrf_fuse, HybridRetriever, Spec 008 retro F4: duplicated standalone open wiring, BM25Retriever, build_access_filter, check_hit fail-closed re-check (+23 more)

### Community 211 - "test_ci_workflow.py"
Cohesion: 0.22
Nodes (8): _effective_env(), load_workflow(), _mutated_text(), _step_named(), _steps(), TestLoadWorkflow, TestRealWorkflow, workflow_problems()

### Community 212 - "Spec 007 hybrid retrieval"
Cohesion: 0.07
Nodes (39): build_retriever, make index-lexical, lexical package: lexical-v1 tokenizer, FTS5 store, builder, standalone bm25 without Qdrant or extra (IndexIdentity, freshness), Current goal: Specs 001-008 complete; Spec 008 verified and merged into main (1107b67), plan next spec, Known issue: BM25 statistics corpus-wide per file; needs per-scope files for roles, Known issue: legacy chillu sequence does not match atomic chillu in BM25, Known issue: evaluation-data gaps (ml goldens, relevant_section_ids empty) (+31 more)

### Community 213 - "test_prompt_switch.py"
Cohesion: 0.10
Nodes (38): Implementation, Review, T7 — round 1, User decision, _as_int(), _block(), _check_lines(), evaluate() (+30 more)

### Community 214 - "check_target_allowed"
Cohesion: 0.18
Nodes (13): Implementation, T3 — round 3, User decision, check_target_allowed(), _inside_git_work_tree(), _is_git_ignored(), LexicalTargetRefusedError, _git_repo() (+5 more)

### Community 215 - "Readiness"
Cohesion: 0.11
Nodes (9): get_ready(), _Loader, Readiness, ReadinessSnapshot, test_abandoned_inference_orders_after_the_other_reasons(), test_abandoned_inference_reason_comes_and_goes(), test_each_degraded_reason_and_the_breaker_states(), test_ready_ok_has_no_reasons() (+1 more)

### Community 216 - "test_concurrency.py"
Cohesion: 0.15
Nodes (10): down_client(), write_serving(), _burst(), _Clock, _comparable(), _ready_app(), _Switch, test_concurrent_requests_match_the_same_request_alone() (+2 more)

### Community 217 - "test_serving_config.py"
Cohesion: 0.08
Nodes (36): `config/serving.yaml` schema 1.1, Interfaces / models, Log line (`logs.py`), Implementation, Review, T2 — round 1, User decision, T2 — Serving configuration 1.1 and budget checks (+28 more)

### Community 220 - "T6 — suite v4 (round 1, stage 4)"
Cohesion: 0.22
Nodes (9): Commands for the user (not run by the agent), Implementation, Open items before the T6 task review, Owner and fluent-speaker review, 2026-11-13 (user decisions, verbatim), Suite v4 contents, T6 — suite v4 (round 1, stage 4), Test changes (each listed), User decisions (2026-11-13, after stage 4) (+1 more)

### Community 221 - "lifespan.py"
Cohesion: 0.05
Nodes (44): _close_generator(), PhaseOne, _refuse_fake_providers(), run_phase_one(), _safe_message(), StartupError, test_disabled_fake_reranker_is_not_refused_at_startup(), test_fake_provider_outside_fake_mode_is_refused_at_startup() (+36 more)

### Community 222 - "MonkeyPatch"
Cohesion: 0.09
Nodes (35): Closed by Spec 016 (moved 2026-12-14, T7), Shared security CLI run (`test_security_eval.py`), Acceptance criteria, Goal, 016 — CI/CD Task Reviews, Cold run (T4 approval push 941378b — user report, 2026-12-12), Implementation, Implementation (+27 more)

### Community 223 - "versions"
Cohesion: 0.29
Nodes (6): schema_version, versions, files, prompt_id, prompt_version, sha256

### Community 224 - "016 — CI/CD Design"
Cohesion: 0.15
Nodes (12): 016 — CI/CD Design, Alternatives / deferred decisions, Data flow, Decisions to record (T5), Design summary, Error and failure behavior, Interfaces / models, Observability (+4 more)

### Community 225 - "test_bound_path_refuses_lexical_v1_under_lexical_v2"
Cohesion: 0.08
Nodes (15): build(), assert_tokenizer_refusal(), CountingClient, _Guard, guard_opens(), wrapping(), pub(), stable() (+7 more)

### Community 226 - "Spec 002 document model and repository"
Cohesion: 0.09
Nodes (26): Completion: retrospective, Spec-Review commit, merge, verified status, Spec orchestrator loop (route, role subagents, user approval, merge), Pydantic document models and enums, GET /health endpoint, make setup, packages core/rag/observability skeletons, task-gated spec skills and skills-sync, task State lifecycle and spec/NNN branches (+18 more)

### Community 227 - "011 — Multilingual Reranking Requirements"
Cohesion: 0.08
Nodes (25): 011 — Multilingual Reranking Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+17 more)

### Community 228 - "Round 1 — 2026-11-13"
Cohesion: 0.18
Nodes (10): Cross-task consistency, Deviations from the approved plan, Documentation reconciled, Final handoff, Notes for the next spec, Protected-data check, Remediation required, Round 1 — 2026-11-13 (+2 more)

### Community 229 - "stack.py"
Cohesion: 0.05
Nodes (32): Acceptance criteria, T7 — Documentation, decisions, user smoke check and handoff, Verification, RerankerUnavailableError, RerankSkipReason, LockedReranker, _ms(), _close_quietly() (+24 more)

### Community 230 - ".test_rule6_forbidden_text"
Cohesion: 0.21
Nodes (6): Implementation, Review, T4 — round 2, User decision, _load_check_module(), TestModelFreeCheck

### Community 231 - "test_suite_v4.py"
Cohesion: 0.24
Nodes (7): manifest(), rows(), test_candidate_decisions_and_promotions(), test_v3_dataset_files_match_their_committed_hashes(), test_v3_manifest_differs_from_v4_lineage_only_in_status(), test_v3_rows_equal_their_v4_copy_except_suite_id(), test_v4_manifest_counts_and_lineage()

### Community 236 - "test_rerank_config.py"
Cohesion: 0.40
Nodes (8): test_1_3_loads_all_fields(), test_1_3_requires_the_block(), test_disabled_block_may_omit_the_revision(), test_invalid_values_are_refused_naming_the_key(), test_older_schemas_load_with_reranking_off(), test_older_schemas_refuse_a_rerank_block(), v13(), write()

### Community 237 - "test_route_security.py"
Cohesion: 0.11
Nodes (11): test_create_app(), test_health_endpoint_returns_ok(), _answer_logs(), _assert_clean(), _clients(), _document_ids(), _SharedClient, test_route_hides_forbidden_documents_on_every_serving_path() (+3 more)

### Community 238 - "serving.yaml"
Cohesion: 0.10
Nodes (19): breaker, cooldown_s, failure_threshold, budget, embed_cap_s, min_generation_s, request_s, rerank_cap_s (+11 more)

### Community 239 - "tokenizer.py"
Cohesion: 0.15
Nodes (12): R3 — Tokenizer `lexical-v1` (`lexical/tokenizer.py`), _is_token_char(), LexicalTokenizer, query_terms(), _query_terms_from(), QueryTerms, tokenize(), _tokenize_after_nfc() (+4 more)

### Community 240 - "Round 1 — 2026-12-10"
Cohesion: 0.17
Nodes (11): 015 — Prompt v2 Spec Review (retrospective), Architecture and security notes, Documentation reconciled, Final handoff, Findings, Protected-data check, Remediation required, Round 1 — 2026-12-10 (+3 more)

### Community 241 - "Components / boundaries"
Cohesion: 0.17
Nodes (11): Components / boundaries, `Makefile`, Model-free check (`tools/ci/check_model_free_env.py`), Required-mode tests, v1 reference fixtures (R6), Workflow contract test (`tests/test_ci_workflow.py`), Workflow (`.github/workflows/ci.yml`), T4 — Workflow, model-free check and contract test (+3 more)

### Community 242 - "test_integration_exit_rule.py"
Cohesion: 0.20
Nodes (7): Implementation, Review, T1 — round 1, User decision, _run_make(), test_empty_collection_exits_nonzero_under_flag(), test_empty_collection_still_exits_zero_without_flag()

### Community 244 - "evaluation/cli.py"
Cohesion: 0.08
Nodes (33): Implementation, Review, Review, T4 — round 1, User decision, _authority_map(), collect(), _compare() (+25 more)

### Community 246 - "DocumentRepository Protocol (async)"
Cohesion: 0.33
Nodes (6): DocumentRepository Protocol (async), KnowledgeDocument model, Spec 002 retrospective round 1, Spec 002 task review log (T3-T9), Spec 002 Document model and repository (verified), Acceptance dry run on Spec 002 T3

### Community 247 - "test_authorization_isolation.py"
Cohesion: 0.21
Nodes (4): client_with_forbidden(), FilterDroppingIndex, test_forbidden_points_are_never_returned(), test_store_dropping_the_filter_fails_closed()

### Community 251 - "Round 1 — 2026-11-03"
Cohesion: 0.18
Nodes (10): 009 — Chunking Experiments: Retrospective Review, Documentation reconciled, Extra checks (user-requested), Final handoff, Findings, Patterns in `task-reviews.md`, Protected-data check, Remediation required (+2 more)

### Community 253 - "Round 1 — 2026-12-07"
Cohesion: 0.18
Nodes (10): 014 — Retrieval Time Bound Retrospective, Documentation reconciled, Final handoff, Findings, Notes for the next spec, Protected-data check, Remediation required, Round 1 — 2026-12-07 (+2 more)

### Community 254 - "Review"
Cohesion: 0.18
Nodes (10): Implementation, Review, Spec 011 — task reviews, T5 — round 1, T6 — round 1, User decision (2026-11-06), User decision (2026-11-06), User decision (2026-11-06, approval) (+2 more)

### Community 255 - "generators"
Cohesion: 0.28
Nodes (4): generators(), build(), lexical_handles(), serving_environment()

### Community 256 - "SlotPool"
Cohesion: 0.20
Nodes (3): SlotPool, test_slot_pool_unit(), _Run

### Community 257 - "T1 — round 1"
Cohesion: 0.67
Nodes (3): Implementation, T1 — round 1, User decision

### Community 258 - "FallbackRetriever"
Cohesion: 0.15
Nodes (14): Fallback authorization invariant (same ResolvedAccess), BM25Retriever (identity, lexical), classify_model_error, classify_qdrant_error, Qdrant client lifecycle gap, FallbackRetriever, Hugging Face error shapes (T1 As-built), HybridRetriever / rrf_fuse (unchanged, fail closed) (+6 more)

### Community 260 - "016 — CI/CD Tasks"
Cohesion: 0.20
Nodes (9): 016 — CI/CD Tasks, T3 — v1 reference fixtures for `test_suite_v2.py`, T5 — Skills and `WORKFLOW.md`: integration tests in the local loop, T6 — User-run GitHub Actions check, T7 — Documentation, decisions and final verification, Verification, Verification, Verification (+1 more)

### Community 262 - "lexical/ package (Spec 007)"
Cohesion: 0.22
Nodes (9): D060 Standalone lexical freshness, Standalone freshness proves lexical file matches repository, not live Qdrant (D060), lexical/cli.py (make index-lexical writes only git-ignored file), freshness.py (verify_fresh, chunk digest recomputed from repository), lexical/ package (Spec 007), store.py (SQLite FTS5: chunks table, chunk_terms FTS5 table, settings row; LexicalIndex.open, bind_to, search), tokenizer.py (lexical-v1), make index-lexical (+1 more)

### Community 267 - "DocumentRepository"
Cohesion: 0.29
Nodes (7): Roadmap 2 - Document model + repository, KnowledgeDocument, Manifest/schema validation, S3DocumentRepository and external storage, Document manifest, DocumentRepository, LocalDocumentRepository

### Community 268 - "R8 — Evaluation results for degraded runs"
Cohesion: 0.40
Nodes (6): Acceptance criteria, Acceptance criteria, R8 — Evaluation results for degraded runs, R9 — `eval-compare` by served strategy, index_settings=None refusal rule (T3 F2), T5 Result 2.2 and eval-compare by served strategy

### Community 269 - "Evaluation tooling"
Cohesion: 0.36
Nodes (8): Custom retrieval metrics (plain Python), DeepEval (not yet a dependency), Evaluation tooling, Generation/e2e metrics (correctness, faithfulness, citations, refusal), GitHub Actions, LLM-as-judge not sole source of truth, Primary retrieval metrics (Recall@5, MRR, HitRate@5), pytest

### Community 271 - "Review"
Cohesion: 0.32
Nodes (5): Review, lexical_dir(), _no_qdrant(), test_relative_env_dir_resolves_against_repo_root(), test_relative_output_resolves_against_repo_root()

### Community 272 - "R4 — Freshness check from the repository"
Cohesion: 0.25
Nodes (8): Acceptance criteria, Acceptance criteria, R3 — Lexical index without Qdrant, R4 — Freshness check from the repository, R5 — `bm25` without Qdrant or the `bge-m3` extra, bge_m3 import move in ingestion/cli.py (T3 F1), T1 unexplained 14-minute integration hang, T3 bm25 without Qdrant or extra; one open path

### Community 273 - "test_a_forbidden_hit_injected_after_the_stage_fails_each_rerank_path"
Cohesion: 0.25
Nodes (3): test_a_forbidden_hit_injected_after_the_stage_fails_each_rerank_path(), test_a_forbidden_hit_injected_into_a_path_fails_the_gate_naming_it(), injecting()

### Community 274 - "Way2Australia AI Platform Master Implementation Plan"
Cohesion: 0.25
Nodes (8): Way2Australia AI Platform Master Implementation Plan, Phase 1 Definition of Done, Phase 1 Scope (public/guest RAG), Phase 2 Knowledge Operations, Recruiter / portfolio story, Project Mission, S3DocumentRepository, Seven-day Phase 1 execution plan

### Community 275 - "open_retrieval / OpenedRetrieval"
Cohesion: 0.29
Nodes (7): open_retrieval / OpenedRetrieval, Open-time fallback lasts for the run, Qdrant connect/query timeouts (config 1.1), retrieval_client_factory, Review F1: open-time outage serves whole run, Review F4: duplicated standalone open wiring, Review F5: bind_to scroll fallback untested end to end

### Community 276 - "test_changed_unanswerable_field_is_a_problem_without_text"
Cohesion: 0.47
Nodes (4): edit_jsonl(), root(), test_changed_unanswerable_field_is_a_problem_without_text(), change()

### Community 278 - "014 — Retrieval Time Bound Task Reviews"
Cohesion: 0.29
Nodes (6): 014 — Retrieval Time Bound Task Reviews, Smoke check record (user-run, real stack, `anthropic` / `claude-sonnet-5-5`), T4 — round 1, T7 — round 1, User decision, User decision

### Community 281 - "Evaluation result format 2.2"
Cohesion: 0.33
Nodes (6): eval-compare by served strategy (mixed refused), Latency grouped by served path, Evaluation result format 2.2, RetrievalResult marking (requested_strategy, fallback_reason), Review F2: result 2.2 does not record fallback stage, T4 deviations (header only on fallback, requested_strategy by wrapper)

### Community 283 - "Review"
Cohesion: 0.50
Nodes (4): Implementation, Review, T3 — round 2, test_default_embedder_identity_equals_the_bge_m3_adapter_identity()

### Community 284 - "014 — Retrieval Time Bound Design"
Cohesion: 0.20
Nodes (9): 014 — Retrieval Time Bound Design, Alternatives / deferred decisions, Budget decision (recorded), Data flow, Error and failure behavior, Observability, Phase 2 compatibility / migration, R18 — cap derivation (+1 more)

### Community 285 - "R12 — Real runs (user-owned gate)"
Cohesion: 0.33
Nodes (6): Acceptance criteria, R12 — Real runs (user-owned gate), Spec 007 BM25 and hybrid reference results, T7 real runs: fallback-only and Qdrant-up results, T7 — Real runs (user-owned gate), Verification

### Community 287 - "T5 — round 1"
Cohesion: 0.40
Nodes (5): Implementation, Review, T5 — round 1, User decision, Warm run (T5 approval push 84af093 — user report, 2026-12-14)

### Community 290 - "Spec 008 Retrieval Fallback Requirements"
Cohesion: 0.50
Nodes (4): Change log, Spec 008 Retrieval Fallback Requirements, Spec 008 Retrospective Review round 1, Review F3: missing change-log lines (resolved)

### Community 292 - "default_lexical_dir"
Cohesion: 0.50
Nodes (4): default_lexical_dir(), test_default_location_is_allowed(), test_lexical_location_is_git_ignored(), test_runtime_setting_defaults_and_blank()

### Community 304 - "T6 — round 1"
Cohesion: 0.67
Nodes (3): Post-T6 run (T6 approval push bc0e70a — user report, 2026-12-14; does not replace the cold and warm records), T6 — round 1, User decision

## Ambiguous Edges - Review These
- `Task-gated agent workflow loop` → `graphify skill pointer`  [AMBIGUOUS]
  .claude/CLAUDE.md · relation: conceptually_related_to

## Knowledge Gaps
- **379 isolated node(s):** `way2australia-api`, `way2australia-core`, `way2australia`, `way2australia-observability`, `spec/NNN branch and Spec-Task trailers` (+374 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 2591 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **76 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `open_retrieval()` connect `open_retrieval` to `RetrievalResult`, `DenseIndex`, `argparse`, `FakeReranker`, `test_applicability.py`, `Factory`, `classify_reranker_error`, `load_retrieval_config`, `AnswerService`, `GeneratorOutput`, `DenseIndex`, `Spec 012 — task reviews`, `StackHolder`, `ingestion/cli.py`, `008 — Retrieval Fallback Requirements`, `retrieval_eval.py`, `test_generation_eval.py`, `collections_abc`, `FakeTokenizer`, `pytest`, `Requirements traceability`, `security_eval.py`, `client_at`, `test_stack.py`, `Review`, `_generation`, `test_opening_lifecycle.py`, `013 — HTTP Route and Serving Policy Requirements`, `test_breaker.py`, `FallbackReason`, `AnswerHandling`, `Round 1 — 2026-11-04`, `test_bound_path_refuses_lexical_v1_under_lexical_v2`, `Round 1 — 2026-11-13`, `stack.py`, `test_serving_startup.py`, `012 — Grounded Generation Requirements`, `evaluation/cli.py`, `RetrievalConfigurationError`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 100 inferred relationships involving `open_retrieval()` (e.g. with `Closed by Spec 013 (moved 2026-11-27, T9)` and `Implementation detail by spec (as merged)`) actually correct?**
  _`open_retrieval()` has 100 INFERRED edges - model-reasoned connections that need verification._
- **What connects `way2australia-api`, `way2australia-core`, `way2australia` to the rest of the system?**
  _379 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_compare.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12003968253968254 - nodes in this community are weakly interconnected._
- **Why does `Change log` connect `DenseIndex` to `security_eval.py`, `strategy.py`, `LocalDocumentRepository`, `compare.py`, `open_retrieval`, `Spec 007 hybrid retrieval`, `007 — Hybrid Retrieval Requirements`, `check_target_allowed`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 50 inferred relationships involving `LocalDocumentRepository` (e.g. with `_check_lexical()` and `fake_lexical()`) actually correct?**
  _`LocalDocumentRepository` has 50 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Task-gated agent workflow loop` and `graphify skill pointer`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._