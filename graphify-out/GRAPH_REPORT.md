# Graph Report - way2australia  (2026-12-10)

## Corpus Check
- 443 files · ~605,480 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 40 file(s) not represented in the graph (top: (none) 20, .jsonl 17, .mdc 1)

## Summary
- 8010 nodes · 25372 edges · 313 communities (232 shown, 81 thin omitted)
- Extraction: 75% EXTRACTED · 25% INFERRED · 0% AMBIGUOUS · INFERRED: 6347 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d54fb0f3`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_compare.py
- test_deadline.py
- test_fallback.py
- DenseIndex
- test_validate.py
- FakeReranker
- LexicalIndex
- test_index.py
- test_time_bound.py
- Factory
- IngestionConfigurationError
- test_open_retrieval_bm25_builds_no_embedder_and_no_client
- test_retrieval_eval.py
- compare.py
- test_lexical_cli.py
- test_suite_v2.py
- LockedEmbedder
- AnswerService
- QdrantIndexStore
- ._open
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
- main.py
- StackHolder
- 010 — Multilingual Retrieval Requirements
- test_lexical_standalone.py
- 009 — Chunking Experiments Requirements
- Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)
- KnowledgeDocument
- ingestion/test_service.py
- test_legacy_baseline_snapshot.py
- Spec 006 evaluation framework
- typing
- Workflow Reviewer
- LocalDocumentRepository
- dense
- open_retrieval
- 014 — Retrieval Time Bound Requirements
- Ingestion (Phase 1 baseline, Spec 004)
- Stable command surface (target interface; implemented targets listed)
- re
- HeadingChunker
- retrieval_eval.py
- test_generation_eval.py
- re
- OptionalDependencyError
- DECISIONS.md architecture decision log
- FakeTokenizer
- MonkeyPatch
- ingestion.yaml
- Evaluation Phase 1 framework (Spec 006)
- rendered_prompt
- generation_eval.py
- Review
- EvaluationConfigurationError
- transcript_metrics.py
- make eval-retrieval
- evaluation/validate.py
- test_manifest_validation.py
- metrics.py
- embedder
- Phase 1 RAG query pipeline
- build_lexical_index
- AbandonedWork
- PromptConfigurationError
- Evaluation Suite (public-eval-v1)
- test_rerank_eval.py
- test_baseline.py
- embedder
- repositories/__init__.py
- pytest
- TestRunsBudgetedMake
- retrieval.yaml
- test_breaker.py
- pytest
- FallbackReason
- rerank
- Backend stack
- embedder
- roles
- AWS target
- Factory
- Roadmap 10 - Grounded generation + citations
- Repository Structure
- test_cli_unchanged.py
- AnswerHandling
- test_rerank_bge.py
- Phase 2 - Knowledge Operations
- CURRENT_STATE.md current state document
- healthcheck
- Constitution
- output
- test_anthropic_api.py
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
- Path
- RetrievalAuthorizationError
- test_strategy.py
- check_hit (fail-closed re-check)
- Knowledge Schema and Metadata
- retrieval_identity
- 015 — Prompt v2 Requirements
- QdrantIndexStore
- Baseline runner and result JSON
- 006 Evaluation Framework Tasks
- NAATI CCL booking, fees, cancellation, results and credential validity
- eval-security
- precedence
- Phase 1 - Production-oriented RAG
- NAATI CCL candidate rules and test-day setup
- dedupe_documents
- EligibilityPolicy / GUEST_PUBLIC_POLICY
- Product Context
- rrf_fuse
- verify_budget.py
- DroppedClauseLexical
- NAATI CCL test format, scoring and results
- yaml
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
- FallbackRetriever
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
- ServingStack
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
- generation/config.py
- generation_poisoned_evidence
- test_content_hash.py
- test_stack.py
- make retrieve
- FakeGenerator
- policy
- Spec 010 — task reviews
- LoadedSuite
- test_opening_lifecycle.py
- counting
- 013 — HTTP Route and Serving Policy Requirements
- test_goldens.py
- make index-lexical
- test_eligibility.py
- .search
- Spec 005 dense retrieval baseline
- CaptureFixture
- D055 Default strategy is hybrid (Spec 007)
- test_prompt_switch.py
- check_target_allowed
- Readiness
- test_concurrency.py
- test_serving_config.py
- open_spy
- EvaluationSchemas
- T6 — suite v4 (round 1, stage 4)
- lifespan.py
- baseline.py
- versions
- D049 Suite public-eval-v2 and the closed v1 reference (Spec 007)
- test_bound_path_refuses_lexical_v1_under_lexical_v2
- Spec 002 document model and repository
- hybrid
- Round 1 — 2026-11-13
- stack.py
- real_hybrid
- T4 — round 1
- Spec 003 task-gated agent workflow
- build_security_index
- serving.yaml
- script_mix
- D050 SQLite FTS5 lexical store, not Qdrant sparse vectors (Spec 007)
- Target repository shape (apps, packages, knowledge, sources, evaluation, tests, config, experiments, analytics, prompts, docs, infra)
- ClaudeLimits
- evaluation/cli.py
- DocumentRepository Protocol (async)
- test_models.py
- Round 1 — 2026-11-27
- generation/conftest.py
- Round 1 — 2026-12-07
- read_result
- generators
- hook_env
- T1 — round 1
- FallbackRetriever
- T6 — preparation (round 1)
- test_slices.py
- hybrid_indexed
- subprocess
- R8 — Evaluation results for degraded runs
- Eligible failures: Qdrant connect/network, Qdrant timeout, model load/download failure with network __cause__
- test_failed_write_removes_partial_file
- test_client_construction_credential_failure_is_a_configuration_error
- Authorization enforced before generation
- RecursiveChunker
- Way2Australia AI Platform Master Implementation Plan
- T6 — model choice, default config and v4 candidates (round 1, stage 3)
- test_changed_unanswerable_field_is_a_problem_without_text
- ReleasingLock
- TestAgentAndBudget
- T3 — `lexical-v1` tokenizer, lexical store and `make index-lexical`
- Roadmap 3 - Ingestion baseline
- Scripted
- Review
- 014 — Retrieval Time Bound Design
- test_hybrid_closes_retrieval_when_answer_errors
- stalled_port
- _Factory
- T5 — Security gate across chunkers
- T4 — round 1
- counting
- counting
- _no_aws_environment

## God Nodes (most connected - your core abstractions)
1. `open_retrieval()` - 141 edges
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
- `Traceability` --references--> `judge()`  [INFERRED]
  .kiro/specs/015-prompt-v2/requirements.md → packages/rag/src/way2australia_rag/evaluation/generation_security.py
- `Acceptance criteria` --references--> `gate_applies()`  [INFERRED]
  .kiro/specs/015-prompt-v2/requirements.md → packages/rag/src/way2australia_rag/evaluation/generation_security.py
- `Change log` --references--> `gate_applies()`  [INFERRED]
  .kiro/specs/015-prompt-v2/requirements.md → packages/rag/src/way2australia_rag/evaluation/generation_security.py
- `Change log` --references--> `run_retrieval_evaluation()`  [INFERRED]
  .kiro/specs/009-chunking-experiments/requirements.md → packages/rag/src/way2australia_rag/evaluation/retrieval_eval.py
- `T4 review follow-ups (planner amendment 2026-11-02)` --references--> `run_retrieval_evaluation()`  [INFERRED]
  .kiro/specs/009-chunking-experiments/tasks.md → packages/rag/src/way2australia_rag/evaluation/retrieval_eval.py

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

## Communities (313 total, 81 thin omitted)

### Community 0 - "test_compare.py"
Cohesion: 0.12
Nodes (56): case(), doc(), doc21(), doc22(), ranked(), refusal(), run(), run_cross() (+48 more)

### Community 1 - "test_deadline.py"
Cohesion: 0.06
Nodes (22): test_413_is_a_configuration_error_on_bedrock_too(), Clock, _config(), StubClient, _anthropic(), _bedrock(), BlockingGenerator, _join() (+14 more)

### Community 2 - "test_fallback.py"
Cohesion: 0.11
Nodes (25): access(), client_at(), factory(), Fallback, open_hybrid(), Primary, run_cli(), stalled_port() (+17 more)

### Community 3 - "DenseIndex"
Cohesion: 0.19
Nodes (20): DenseIndex, build(), DroppedClauseIndex, guest(), pub(), retriever(), _shape(), SpyIndex (+12 more)

### Community 4 - "test_validate.py"
Cohesion: 0.14
Nodes (31): edit_rows(), edit_suite(), root(), run(), test_active_golden_without_relevant_documents(), test_candidate_ineligible_document_is_not_unknown(), test_candidate_not_suggested(), test_candidate_referenced_by_suite() (+23 more)

### Community 5 - "FakeReranker"
Cohesion: 0.03
Nodes (92): 011 — Multilingual Reranking Design, Alternatives / deferred decisions, As-built notes, Components / boundaries, Error and failure behavior, Latency scaling, Observability, Package / file placement (+84 more)

### Community 6 - "LexicalIndex"
Cohesion: 0.10
Nodes (28): Lexical store and freshness (R3, R7), LexicalIndex, _read_only_connection(), _active_list(), resolve_lote(), build_lexical(), _doc_sets(), _dropped_lote_setup() (+20 more)

### Community 7 - "test_index.py"
Cohesion: 0.14
Nodes (41): IndexBindingError, bound_index(), client(), failing_client(), fake_info(), http_client(), make_settings(), open_index() (+33 more)

### Community 8 - "test_time_bound.py"
Cohesion: 0.05
Nodes (36): ClientFactory, indexed_client(), wait_for(), _SharedClient, _answer_logs(), _assert_no_cap_fallbacks(), _Clock, _document_ids() (+28 more)

### Community 9 - "Factory"
Cohesion: 0.06
Nodes (40): Implementation, Implementation, Review, T5 — round 1, T6 — round 1, User decision (2026-11-06), User decision (2026-11-06), User decision (2026-11-06, approval) (+32 more)

### Community 10 - "IngestionConfigurationError"
Cohesion: 0.04
Nodes (62): Implementation, Implementation, Implementation, Implementation, Implementation, Review, Review, Review (+54 more)

### Community 11 - "test_open_retrieval_bm25_builds_no_embedder_and_no_client"
Cohesion: 0.19
Nodes (6): User decision, test_eval_cli_bm25_needs_neither_qdrant_nor_the_embedder(), block_model_stack(), Raises, test_open_retrieval_bm25_builds_no_embedder_and_no_client(), test_retrieve_cli_bm25_needs_neither_qdrant_nor_the_model()

### Community 12 - "test_retrieval_eval.py"
Cohesion: 0.10
Nodes (44): write_document(), equivalence_suite(), test_a_reranker_without_the_flag_or_depth_is_refused(), test_reranking_off_has_null_identity_and_no_rerank_unanswerable_keys(), test_unanswerable_rerank_distributions_are_informational(), basic_suite(), build(), chunks_per_document_dense() (+36 more)

### Community 13 - "compare.py"
Cohesion: 0.11
Nodes (38): Implementation, Review, T7 — round 1, User decision, _changed(), _chunker_text(), compare(), Comparison (+30 more)

### Community 14 - "test_lexical_cli.py"
Cohesion: 0.20
Nodes (20): lexical_dir(), _no_qdrant(), run(), test_bad_config_exits_2(), test_cased_name_cannot_write_into_the_real_repository(), test_env_dir_into_tracked_directory_is_refused(), test_file_holds_the_identity_and_no_chunk_text_is_printed(), test_lexical_location_is_git_ignored() (+12 more)

### Community 15 - "test_suite_v2.py"
Cohesion: 0.06
Nodes (52): golden_count(), suite_with_statuses(), test_exclusions_counted_by_status(), test_suggested_never_returned(), committed(), edit_jsonl(), lines(), manifest() (+44 more)

### Community 16 - "LockedEmbedder"
Cohesion: 0.09
Nodes (26): build_log_record(), rerank_label(), Data flow, Per-request timing (`serving/timing.py`, R14), Implementation, Review, T6 — round 1, User decision (+18 more)

### Community 17 - "AnswerService"
Cohesion: 0.04
Nodes (73): Data flow, Phase 2 compatibility / migration, Task outline (for the tasks gate), Requirements traceability, Implementation, Review, Review, Review (+65 more)

### Community 18 - "QdrantIndexStore"
Cohesion: 0.06
Nodes (42): chunker_for_result(), _canary_points(), IndexSettingsMismatchError, build_index_settings(), IndexSettings, IndexedDocument, IndexPoint, QdrantIndexStore (+34 more)

### Community 19 - "._open"
Cohesion: 0.08
Nodes (12): EmbedderInfo, FilterDroppingIndex, test_forbidden_points_are_never_returned(), test_store_dropping_the_filter_fails_closed(), docs(), RaisingEmbedder, retriever(), test_a_network_failure_during_model_load_is_unavailable() (+4 more)

### Community 20 - "007 — Hybrid Retrieval Requirements"
Cohesion: 0.05
Nodes (39): BM25Retriever with SQL access clause, eval-compare identity rules (R10), HybridRetriever (dense leg then BM25 leg, no single-leg fallback), lexical-v1 tokenizer (NFC, ZWJ/ZWNJ dropped, L/N/Mn/Mc token chars, 64-term cap), Result format 2.1 and security result 1.1, config/retrieval.yaml and build_retriever strategy factory, Security gate over dense, bm25 and hybrid, SQLite FTS5 lexical store (derived, git-ignored, bound to dense index) (+31 more)

### Community 21 - "test_validate_knowledge.py"
Cohesion: 0.22
Nodes (26): load(), test_bad_date_fails_loading_naming_document_and_field(), test_seed_corpus_still_loads(), test_valid_date_loads(), build_repo(), metadata(), problems_for(), run_cli() (+18 more)

### Community 22 - "retrieval/test_access.py"
Cohesion: 0.09
Nodes (25): Alternatives / deferred decisions, Acceptance criteria, Notes for the next spec, Acceptance criteria, R9 — Unchanged behaviour and protected paths, AccessContext, Role, resolve_access() (+17 more)

### Community 23 - "BGE-M3 Adapter"
Cohesion: 0.06
Nodes (18): Model Preferences, Agent Skills README, Implementation Checklist, Spec Implementer Skill, task-reviews.md Implementation Block, Design Template, Change Log, Requirements Template (+10 more)

### Community 24 - "day1_baseline.yaml"
Cohesion: 0.05
Nodes (33): Day-1 Usage, document_manifest.jsonl, golden_public.jsonl, Source-of-Truth Policy, chunking, overlap_tokens, strategy, target_tokens (+25 more)

### Community 25 - "Spec 004 ingestion baseline"
Cohesion: 0.10
Nodes (25): HeadingChunker heading v1 2000-char cap, Embedder Protocol, fake and BGE-M3 adapter, IngestionService change detection, make ingest and config/ingestion.yaml, 17-field PointPayload and UUIDv5 point IDs, QdrantIndexStore with companion settings collection, Heading chunking only synthetic-tested, none of 13 docs has headings, Spec 004 open review findings (T3 F1, T5 F2, T7 F1-F3, T8 F1, retro F1) (+17 more)

### Community 26 - "GeneratorOutput"
Cohesion: 0.04
Nodes (69): 012 — Grounded Generation Design, Alternatives / deferred decisions, As-built notes, Bedrock adapter, Components / boundaries, Direct Anthropic API generator (2026-11-10 amendment, T5b), Interfaces / models, `make ask` (+61 more)

### Community 27 - "test_suite_v3.py"
Cohesion: 0.12
Nodes (26): Implementation, Review, T1 — round 1, User decision, candidate_row(), candidates(), errors(), manifest() (+18 more)

### Community 28 - "index_factory"
Cohesion: 0.16
Nodes (19): clean_env(), index_factory(), real_factory(), run(), test_bad_top_k_exits_2(), test_existing_output_exits_2_before_qdrant(), test_fake_embedder_exits_2_before_qdrant(), test_filter_carries_the_server_tenant() (+11 more)

### Community 29 - "Evaluation CLI Tests"
Cohesion: 0.12
Nodes (31): assert_invalid(), document_fields(), make_document(), test_blank_required_text_is_rejected(), test_document_is_immutable(), test_duplicate_lote_languages_are_rejected(), test_effective_window_must_be_ordered(), test_empty_lote_languages_is_rejected() (+23 more)

### Community 30 - "test_ask_cli.py"
Cohesion: 0.17
Nodes (21): ask(), Factory, test_a_plain_answer_prints_no_handling_line(), test_a_raised_outcome_prints_numeric_tokens(), test_a_safe_redirect_prints_the_handling_line(), test_an_unknown_prompt_version_exits_two_before_any_work(), test_anthropic_without_a_model_id_exits_two(), test_bedrock_without_a_model_id_exits_two() (+13 more)

### Community 31 - "main.py"
Cohesion: 0.08
Nodes (12): get_health(), HealthResponse, get_ready(), get_request_settings(), get_settings(), Settings, configure_logging(), isolate_settings_environment() (+4 more)

### Community 33 - "StackHolder"
Cohesion: 0.04
Nodes (75): embedder(), Model locks (R7), Cross-task consistency, Review, T5 — Serving package: config, locks, stack holder, re-open, readiness model, Verification, As-built notes, Breaker interaction (`retrieval/fallback.py`, D093 amended) (+67 more)

### Community 34 - "010 — Multilingual Retrieval Requirements"
Cohesion: 0.07
Nodes (27): 010 — Multilingual Retrieval Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+19 more)

### Community 35 - "test_lexical_standalone.py"
Cohesion: 0.17
Nodes (19): build_from(), built(), copy_repository(), expected(), first_document_id(), open_it(), remove_document(), repo_at() (+11 more)

### Community 36 - "009 — Chunking Experiments Requirements"
Cohesion: 0.07
Nodes (28): 009 — Chunking Experiments Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+20 more)

### Community 37 - "Retrieval (dense baseline Spec 005, hybrid Spec 007, fallback Spec 008)"
Cohesion: 0.09
Nodes (36): Baseline runner (refuses fake index without --allow-fake; HitRate@k, Recall@k, MRR, p50/p95, min(1,k/N) random expectation), Binding: embedder model ID, revision, vector size, normalization, fake flag and index_version must equal recorded IndexSettings, BM25Retriever(identity, lexical), BM25 statistics (IDF, avg length) computed over every row of a lexical file, build_access_filter (the only filter builder), build_retriever (only place a strategy name becomes a retriever), retrieval_client_factory (Qdrant client with configured timeouts), config/retrieval.yaml (default_strategy hybrid, RRF k 60, depth 50) (+28 more)

### Community 38 - "KnowledgeDocument"
Cohesion: 0.07
Nodes (6): _check_language_code(), KnowledgeDocument, DocumentQuery, CountingEmbedder, ListRepository, IgnoresQueryRepository

### Community 39 - "ingestion/test_service.py"
Cohesion: 0.14
Nodes (26): BoomChunker, doc(), Harness, ShortResultEmbedder, test_bumped_document_version_updates(), test_changed_body_updates(), test_changed_metadata_field_updates(), test_chunk_shrink_leaves_no_orphan() (+18 more)

### Community 40 - "test_legacy_baseline_snapshot.py"
Cohesion: 0.12
Nodes (15): deterministic_clock(), clean_env(), _FixedDatetime, _record_opens(), note(), wrap_func(), inner(), wrap_method() (+7 more)

### Community 41 - "Spec 006 evaluation framework"
Cohesion: 0.11
Nodes (28): 006-candidates.jsonl with 7 suggested rows, make eval-compare, make eval-security hard gate, eval-security five paths, governed suite loader and schemas, make validate-evaluation, Spec 006 retrospective findings (F1 byte-identity, eval-security not in verify), Spec 006 evaluation framework (+20 more)

### Community 42 - "typing"
Cohesion: 0.04
Nodes (24): build_embedder(), format_summary(), main(), _parser(), Embedder, IngestionConfigurationError, IngestionError, DocumentFailure (+16 more)

### Community 43 - "Workflow Reviewer"
Cohesion: 0.07
Nodes (25): Considered and rejected, Evidence, F1 — <title> [waste | quality risk | process slip] (confidence: high/medium/low), Findings, New features and tools (official sources, since <date>), Not measurable here, P1 — <title> (addresses F#; expected saving: ...), Proposals (+17 more)

### Community 44 - "LocalDocumentRepository"
Cohesion: 0.09
Nodes (58): LocalDocumentRepository, build(), guest_access(), real_queries(), run_gate(), security_result(), seed_repository(), spied() (+50 more)

### Community 45 - "dense"
Cohesion: 0.04
Nodes (64): Components / boundaries, R10 — `eval-compare` identity rules (`compare.py`), R12 — Docker test, R1 — Suite v2, R4 — `make index-lexical` (`lexical/cli.py`), R7 — Fusion and `HybridRetriever` (`retrieval/fusion.py`, `hybrid.py`), R8 — Strategy and config (`retrieval/strategy.py`, `config/retrieval.yaml`), R9 — Result format 2.1 (+56 more)

### Community 46 - "open_retrieval"
Cohesion: 0.03
Nodes (97): Closed by Spec 013 (moved 2026-11-27, T9), Implementation, As-built notes, Decisions D056-D062, Spec 008 Retrieval Fallback Design, R3 — Standalone lexical open (`identity.py`, `lexical/store.py`), R5 — `bm25` without Qdrant or the extra (`bm25.py`), R6 — `FallbackRetriever` (`fallback.py`) and `open_retrieval` (`opening.py`) (+89 more)

### Community 47 - "014 — Retrieval Time Bound Requirements"
Cohesion: 0.04
Nodes (48): Design summary, Hard generation cap and budget (R6), 014 — Retrieval Time Bound Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+40 more)

### Community 48 - "Ingestion (Phase 1 baseline, Spec 004)"
Cohesion: 0.10
Nodes (28): BgeM3Embedder (optional bge-m3 extra, dense only), D025-D030, D032 ingestion decisions, DocumentRepository Protocol (get_document, list_documents), Embedder Protocol, FakeEmbedder (deterministic), GUEST_PUBLIC_POLICY, HeadingChunker (heading v1, character cap, stable section_id slugs), IndexSettings and mismatch comparison (+20 more)

### Community 49 - "Stable command surface (target interface; implemented targets listed)"
Cohesion: 0.09
Nodes (27): optional bge-m3 extra (sentence-transformers, PyTorch), D048 graphify tooling, make experiment CONFIG=... (target; records git commit, release, suite, chunker, embedder, strategy, metrics, latency), make format, Knowledge graph graphify (D048), /graphify . --update (user, once per spec after merge), graphify query / path / explain, graphify update . (+19 more)

### Community 50 - "re"
Cohesion: 0.09
Nodes (7): test_chillu_pairs_tokenize_the_same_inside_and_at_end(), test_golden_file_is_the_source_of_the_pins(), test_golden_queries_pin_exact_tokens(), test_module_has_no_language_code_literal(), test_nfd_equals_nfc(), test_unknown_tokenizer_is_refused(), test_v2_matches_v1_without_listed_sequences()

### Community 51 - "HeadingChunker"
Cohesion: 0.05
Nodes (77): R3 — Tokenizer `lexical-v1` (`lexical/tokenizer.py`), collect(), HeadingChunker, _is_word_char(), slugify(), _eligible_document_versions(), versions(), EligibilityPolicy (+69 more)

### Community 52 - "retrieval_eval.py"
Cohesion: 0.07
Nodes (35): Implementation, Review, T5 — round 1, User decision, Implementation, Review, T5 — round 1, User decision (+27 more)

### Community 53 - "test_generation_eval.py"
Cohesion: 0.06
Nodes (46): Implementation, Review, Review, T5 — round 3, User decision, SuiteManifest, _config_copy(), _exact() (+38 more)

### Community 54 - "re"
Cohesion: 0.06
Nodes (27): R4/R5 — Lexical store (`lexical/store.py`, `lexical/build.py`), AccessScope, ApprovalStatus, LanguageScope, LifecycleStatus, SourceAuthority, Chunk, build_payload() (+19 more)

### Community 55 - "OptionalDependencyError"
Cohesion: 0.12
Nodes (12): BgeM3Embedder, group_installed(), test_constructing_does_not_load_the_model(), test_device_none_before_load_and_recorded_after(), test_missing_group_at_load_raises_optional_dependency_error(), test_missing_group_refused_at_construction(), test_model_loaded_once_with_revision_and_batches(), fake_loader() (+4 more)

### Community 56 - "DECISIONS.md architecture decision log"
Cohesion: 0.10
Nodes (30): Evaluation Suite includes goldens, refusal, multilingual, security, regression, Finalized stack: Python/FastAPI, Next.js, Qdrant, SQLite FTS5, BGE-M3, Bedrock, Langfuse, CloudWatch, Terraform ap-south-1, GitHub Actions, agent-skills sync, retrieval_client_factory, D001 Python-first backend, D002 RAG as reusable internal package, D003 Knowledge outside RAG package, D005 Documents are truth; chunks are derived (+22 more)

### Community 57 - "FakeTokenizer"
Cohesion: 0.03
Nodes (120): _check_lexical(), fake_lexical(), 009 — Chunking Experiments Design, Alternatives / deferred decisions, As-built notes, Chunker identity, settings and configuration (R5), Components / boundaries, Cross-index comparison (R8) (+112 more)

### Community 58 - "MonkeyPatch"
Cohesion: 0.10
Nodes (22): build_security_repository(), security_repository(), clean_env(), copy_fixtures(), _lexical_work_dir(), spy_lexical_path(), wrapper(), SpyIndex (+14 more)

### Community 59 - "ingestion.yaml"
Cohesion: 0.10
Nodes (20): chunker, context_prefix, name, overlap_tokens, target_tokens, version, embedder, batch_size (+12 more)

### Community 60 - "Evaluation Phase 1 framework (Spec 006)"
Cohesion: 0.06
Nodes (37): D042-D047, D053, D054 evaluation decisions, Evaluation assets never written by evaluation code (C6); candidates suggested and human-activated, Ingestion eligibility is the only guard against synthetic/unapproved documents; poisoned_public_document is not an authorization case, Evaluation isolation and gates, models.py, suite.py (tolerant typed cases, read-only load_suite), retrieval_eval.py, slices.py, sections.py, schemas.py, validate.py (referencing registry, validate-evaluation checks), Section-level keys <document_id>#<section_id> (+29 more)

### Community 61 - "rendered_prompt"
Cohesion: 0.13
Nodes (40): Implementation, Implementation, check_top_k(), rendered_prompt(), APIConnectionError, APIStatusError, APITimeoutError, _generator() (+32 more)

### Community 62 - "generation_eval.py"
Cohesion: 0.06
Nodes (62): As-built notes, 015 — Prompt v2 Task Reviews, Implementation, Implementation, Implementation, Implementation, Review, Review (+54 more)

### Community 63 - "Review"
Cohesion: 0.06
Nodes (42): _invalid(), post_answer(), AnswerContract, AnswerRequest, PublicCitation, PublicEvidence, PublicReason, PublicStatus (+34 more)

### Community 64 - "EvaluationConfigurationError"
Cohesion: 0.09
Nodes (17): Review, EvaluationConfigurationError, EvaluationError, DatasetRef, _fixture_files(), active_registry_languages(), _mean(), declared_release_id() (+9 more)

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
Cohesion: 0.28
Nodes (17): metadata(), record(), run(), test_duplicate_document_id_rejected(), test_duplicate_document_version_rejected(), test_frontmatter_errors(), test_frontmatter_missing_required_field(), test_frontmatter_parsing_keeps_dates_as_strings() (+9 more)

### Community 69 - "metrics.py"
Cohesion: 0.09
Nodes (24): Implementation, Review, T2 — round 1, User decision, dedupe_sections(), section_key(), section_report(), hit_rate_at_k() (+16 more)

### Community 70 - "embedder"
Cohesion: 0.11
Nodes (17): chunker, context_prefix, name, overlap_tokens, target_tokens, version, embedder, batch_size (+9 more)

### Community 71 - "Phase 1 RAG query pipeline"
Cohesion: 0.17
Nodes (13): Deduplication, context budgeting, evidence ordering, Roadmap 9 - Reranking + context building, Reranker failure to hybrid results, Small documents and chunking strategy, Citation strategy (backend-owned validation), FAQ-aware retrieval experiment, Hybrid retrieval (dense + BM25 + RRF), Production knowledge corpus (+5 more)

### Community 72 - "build_lexical_index"
Cohesion: 0.05
Nodes (67): Implementation, Review, Review, T3 — round 1, User decision, Carry-over clean-ups (R11), What happens to existing lexical files (user request), Implementation (+59 more)

### Community 73 - "AbandonedWork"
Cohesion: 0.07
Nodes (20): 013 — Task Reviews, Implementation, Implementation, Review, Review, T4 — round 1, T7 — round 1, T7 — round 2 (+12 more)

### Community 74 - "PromptConfigurationError"
Cohesion: 0.06
Nodes (30): Implementation, Implementation, T2 — round 1, T2 — round 2, User decision, 015 — Prompt v2 Design, Alternatives / deferred decisions, Components / boundaries (+22 more)

### Community 75 - "Evaluation Suite (public-eval-v1)"
Cohesion: 0.15
Nodes (12): Atomic publish and rollback, Phase 2 audit trail, Controlled document-change workflow (Release Candidate), Evaluation governance states, Evaluation slices, Evaluation Suite (public-eval-v1), Generation metrics, Evaluation impact detection (+4 more)

### Community 76 - "test_rerank_eval.py"
Cohesion: 0.11
Nodes (33): NotComparableError, doc23(), _FieldSpy, go(), multi_chunk(), reranked_run(), test_a_2_4_file_reads_as_not_reranked(), test_a_2_4_reference_compares_with_a_2_5_arm_across_index() (+25 more)

### Community 77 - "test_baseline.py"
Cohesion: 0.09
Nodes (28): client_with_forbidden(), case(), clean_env(), cli_run(), DeviceStub, _git(), run(), seeded() (+20 more)

### Community 78 - "embedder"
Cohesion: 0.14
Nodes (13): chunker, max_chunk_chars, name, version, embedder, batch_size, fake_vector_size, model_id (+5 more)

### Community 79 - "repositories/__init__.py"
Cohesion: 0.06
Nodes (34): DocumentNotFoundError, DocumentRepositoryError, DocumentValidationError, DuplicateDocumentError, ManifestValidationError, split_frontmatter(), _StringDateLoader, normalize_body() (+26 more)

### Community 80 - "pytest"
Cohesion: 0.10
Nodes (45): Test changes (T3/T5b null-default assertions changed; each listed), Implementation, Review, T3 — round 1, User decision, apply_pricing_overrides(), build_generator(), add_prompt_version_argument() (+37 more)

### Community 82 - "retrieval.yaml"
Cohesion: 0.08
Nodes (24): default_strategy, fusion, candidate_depth, k, method, weights, lexical, tokenizer (+16 more)

### Community 83 - "test_breaker.py"
Cohesion: 0.11
Nodes (28): FallbackReason, Clock, fail(), guest(), _open(), Scripted, SpyBm25, status_error() (+20 more)

### Community 84 - "pytest"
Cohesion: 0.12
Nodes (18): test_blank_tenant_refused(), test_empty_tenant_refused(), test_no_language_or_scope_fields(), test_tenant_is_stripped(), test_unknown_role_refused(), test_valid_context_is_frozen(), live_client(), copy_suite() (+10 more)

### Community 85 - "FallbackReason"
Cohesion: 0.04
Nodes (72): 008 — Retrieval Fallback Design, Alternatives / deferred decisions, Data flow, Design summary, Error and failure behavior, Interfaces / models, Observability, Package / file placement (+64 more)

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

### Community 91 - "Factory"
Cohesion: 0.12
Nodes (25): KeepOpenClient, client_factory(), _advice_ok(), clean_env(), Factory, indexed(), retrieve(), test_bad_args_exit_2_without_client() (+17 more)

### Community 92 - "Roadmap 10 - Grounded generation + citations"
Cohesion: 0.20
Nodes (12): Answerability and insufficient-evidence response, Docker, Terraform, EC2, ECR, CloudWatch, IAM, Bedrock, Bedrock Runtime (roadmap), Deferred serving concerns (circuit breaker, startup policy, Qdrant 5xx D062), Dense to BM25 degradation, Roadmap 10 - Grounded generation + citations, Roadmap 13 - Graceful degradation, Roadmap 14 - AWS deployment (+4 more)

### Community 93 - "Repository Structure"
Cohesion: 0.25
Nodes (9): apps/api, apps/web, CloudWatch, Future multimodal mock-test evaluation, Langfuse tracing, packages/core, packages/observability, packages/rag (+1 more)

### Community 94 - "test_cli_unchanged.py"
Cohesion: 0.10
Nodes (21): _ask(), _check_document(), clean_env(), _Declared, _declared(), _declared_row_key(), _Diff, _diffs() (+13 more)

### Community 95 - "AnswerHandling"
Cohesion: 0.11
Nodes (29): Generation-side security rows (R6), Interfaces / models, T2 — Prompt `answer` v2 and `handling`, Verification, _is_outage(), _issued_id(), judge(), select_security_cases() (+21 more)

### Community 96 - "test_rerank_bge.py"
Cohesion: 0.05
Nodes (38): Verification run, 010 — Multilingual Retrieval: Retrospective Review, Deviations from the approved plan, Documentation reconciled, Final handoff, Findings, Patterns in `task-reviews.md`, Protected-data check (+30 more)

### Community 97 - "Phase 2 - Knowledge Operations"
Cohesion: 0.19
Nodes (14): Admin content management, Agent capabilities only where they solve a real product problem, Audit trail, Basic analytics, Candidate evaluation, Change impact analysis, Evaluation Governance (keep/modify/deprecate/replace), Versioned Evaluation Suite (+6 more)

### Community 98 - "CURRENT_STATE.md current state document"
Cohesion: 0.07
Nodes (49): build_retriever, result 2.2 and served-strategy eval-compare, CURRENT_STATE.md current state document, Current goal: Specs 001-008 complete; Spec 008 verified and merged into main (1107b67), plan next spec, Phase 2 Knowledge Release workflow designed not implemented, Public/guest retrieval only in Phase 1; English + Malayalam, Known issue: Qdrant and Hugging Face 5xx not fallback-eligible, Known issue: BM25 statistics corpus-wide per file; needs per-scope files for roles (+41 more)

### Community 99 - "healthcheck"
Cohesion: 0.13
Nodes (14): interval, retries, start_period, test, timeout, container_name, healthcheck, image (+6 more)

### Community 101 - "output"
Cohesion: 0.22
Nodes (11): output(), generate(), generate(), rule_of(), test_a_leading_zero_listing_is_not_an_issued_id(), test_a_marker_inside_a_word_still_counts_as_a_marker(), test_a_single_cited_source(), test_each_rule() (+3 more)

### Community 102 - "test_anthropic_api.py"
Cohesion: 0.11
Nodes (26): _config(), _fake_sdk(), factory(), _generator(), _key(), OptionsStub, _reply(), test_auth_token_alone_is_not_a_credential() (+18 more)

### Community 103 - "test_serving_startup.py"
Cohesion: 0.10
Nodes (31): lifespan(), create_app(), CountingClient, CountingEmbedder, CountingGenerator, CountingReranker, down_client(), fake_settings() (+23 more)

### Community 104 - "Task-gated agent workflow loop"
Cohesion: 0.14
Nodes (12): graphify skill pointer, spec/NNN branch and Spec-Task trailers, spec-implementer skill (one task per run), spec-orchestrator skill, spec-planner skill, spec-reviewer retrospective skill, Task-gated agent workflow loop, task-reviewer skill (read-only) (+4 more)

### Community 106 - "Engineering Conventions"
Cohesion: 0.14
Nodes (13): Authorization metadata (access_scope, owner_user_id, tenant_id), Engineering Conventions, IDs and versions conventions, Knowledge files with provenance, Language metadata (content_language, lote_languages), Logging and tracing hygiene, Domain naming terms, Prompts as versioned assets (+5 more)

### Community 107 - "answer.py"
Cohesion: 0.08
Nodes (14): error_response(), install_error_handlers(), _internal_handler(), invalid_request(), request_id_of(), _validation_handler(), BodySizeMiddleware, replay() (+6 more)

### Community 108 - "Development Workflow"
Cohesion: 0.21
Nodes (12): Branching and commits (spec/NNN, Spec-Task trailer), Development Workflow, Multi-agent handoff, Implementation rule: BLOCKED spec issue, Phase discipline, Protected source-of-truth data, Required spec-reviewer retrospective, Agent skills (orchestrator, planner, implementer, task-reviewer, spec-reviewer) (+4 more)

### Community 109 - "FakeEmbedder"
Cohesion: 0.19
Nodes (11): FakeEmbedder, __init__(), test_conforms_to_protocol(), test_declared_vector_size(), test_default_size_is_64(), test_fake_device_is_none(), test_info_reports_fake_identity(), test_invalid_vector_size_rejected() (+3 more)

### Community 110 - "read_result"
Cohesion: 0.18
Nodes (7): _build_run(), default_output_path(), _mixed(), _num(), _rerank_fields(), _served_strategy(), _unreadable()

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

### Community 117 - "Path"
Cohesion: 0.11
Nodes (25): Implementation, Review, T9 — round 1, User decision, User decision, _cosine_to_query(), test_run_retrieval_evaluation_on_multi_chunk_recursive_index(), _text_with_score_below() (+17 more)

### Community 118 - "RetrievalAuthorizationError"
Cohesion: 0.09
Nodes (24): Acceptance criteria, 010 — Multilingual Retrieval Design, Applicability builders (R3), As-built notes, Components / boundaries, Error and failure behavior, Interfaces / models, Observability (+16 more)

### Community 119 - "test_strategy.py"
Cohesion: 0.20
Nodes (14): Implementation (user-owned runs + agent wrap-up), Review, Review, T5 — round 1, User decision, test_committed_config_loads(), test_good_config_loads(), test_invalid_config_is_refused_naming_the_field() (+6 more)

### Community 120 - "check_hit (fail-closed re-check)"
Cohesion: 0.18
Nodes (10): content-hash-v1 (sole change-detection signal), LocalDocumentRepository, Document manifest and JSON Schema validation, make validate-knowledge, persona_scope spec defect (F2), BgeM3Embedder (optional extra, pinned revision), Embedder Protocol and FakeEmbedder, HeadingChunker and slugify rule (+2 more)

### Community 121 - "Knowledge Schema and Metadata"
Cohesion: 0.20
Nodes (8): Adding a New Language Guide, language_registry.json, Public Assistant Content Boundaries, access_scope, content_language, Knowledge Schema and Metadata, language_scope, lote_languages

### Community 122 - "retrieval_identity"
Cohesion: 0.22
Nodes (9): Commands as run by the user (2026-11-13, on `a0869a5`, clean tree), Implementation, Recorded elsewhere, Result-file checks (agent, from the JSON), Review, T6 files for the reviewer, T6 — v4 runs recorded (round 1, stage 5), User decision (2026-11-13, T6 approved; verbatim) (+1 more)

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

### Community 132 - "dedupe_documents"
Cohesion: 0.11
Nodes (21): Implementation, Review, Review, T4 — round 1, T5 — round 2, T6 — round 1, T6 — round 2, User decision (+13 more)

### Community 133 - "EligibilityPolicy / GUEST_PUBLIC_POLICY"
Cohesion: 0.29
Nodes (7): EligibilityPolicy / GUEST_PUBLIC_POLICY, Security fixtures (valid but ineligible), config/ingestion.yaml and RuntimeSettings, Ingestion pipeline (target vs current state diff), AccessContext and Role (core), resolve_access / ResolvedAccess, W2A_TENANT_ID server tenant setting

### Community 134 - "Product Context"
Cohesion: 0.25
Nodes (8): Phase 2 basic analytics, Assistant behavior rules, Product Context, English and Malayalam language scope, Future personas, Phase 1 guest-only scope, Way2Australia AI product, Source-of-truth priorities

### Community 135 - "rrf_fuse"
Cohesion: 0.14
Nodes (18): Acceptance criteria, Acceptance criteria, Review, T5 — RRF fusion, hybrid retriever and `config/retrieval.yaml`, Verification, point_id(), FusedHit, rrf_fuse() (+10 more)

### Community 136 - "verify_budget.py"
Cohesion: 0.09
Nodes (21): is_non_code(), main(), _repo_root(), search_targets(), skip_nudge(), simple_commands(), _strip_wrappers(), _substitutions() (+13 more)

### Community 137 - "DroppedClauseLexical"
Cohesion: 0.13
Nodes (6): LexicalRow, _DefectiveStage, DroppedClauseLexical, DroppedLoteClauseLexical, defective(), defective()

### Community 138 - "NAATI CCL test format, scoring and results"
Cohesion: 0.39
Nodes (8): NAATI CCL test format, scoring and results, NAATI CCL test, Deduction-based assessment, Begin interpreting within five seconds of chime, NAATI, CCL is not professional interpreter certification, Pass requirement 63/90 overall and 29/45 per dialogue, Results within 4-6 weeks

### Community 139 - "yaml"
Cohesion: 0.13
Nodes (15): test_roles_match_policy_file(), _block(), _language_display_names(), test_answer_v1_hash_matches_registry_and_constant(), test_answer_v2_hash_matches_registry_and_constant(), test_answer_v2_messages_equal_v1_texts(), test_answer_v2_system_text_language_clauses_and_no_language_name(), test_edited_file_without_registry_update_fails() (+7 more)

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
Nodes (19): manifest_document_count(), clean_env(), _factory(), _run(), test_builds_exactly_one_embedder_per_run(), test_collection_base_comes_from_environment(), test_config_refuses_missing_or_floating_revision(), test_config_refuses_unknown_field_and_missing_file() (+11 more)

### Community 150 - "pathlib"
Cohesion: 0.06
Nodes (10): load_production_ingestion_config(), production_chunker(), bge_tokenizer_fixture(), test_match_expression_quotes_and_escapes(), live_client(), test_settings_uses_wrapper(), _assistant(), test_api_request_rows_are_not_counted_twice() (+2 more)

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

### Community 155 - "FallbackRetriever"
Cohesion: 0.04
Nodes (121): Implementation detail by spec (as merged), Spec status table (full rows, as of 2026-11-07), 007 — Hybrid Retrieval Design, Alternatives / deferred decisions, As-built notes, Data flow, Design summary, Error and failure behavior (+113 more)

### Community 156 - "Spec 012 — task reviews"
Cohesion: 0.08
Nodes (25): A. Result-file checks (agent, from the files), Approved thresholds and choice rule (user, 2026-11-13, verbatim), B. Refusal breakdown (status, reason, sub_reason), C. Deadline: generation 32 s against `deadline_s: 30`, Commands as run (correction), D-A smoke-test findings so far (user-run, 2026-11-07; results to follow), D. Spot check, Implementation (+17 more)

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

### Community 169 - "test_graphify_guard.py"
Cohesion: 0.20
Nodes (3): TestMain, TestSimpleCommands, TestSkipNudge

### Community 170 - "Canonical document metadata"
Cohesion: 0.67
Nodes (3): Canonical document metadata, Chunk metadata, Source authority precedence

### Community 179 - "way2australia-rag"
Cohesion: 0.67
Nodes (3): way2australia-api, way2australia-core, way2australia-rag

### Community 189 - "test_answer_route.py"
Cohesion: 0.09
Nodes (35): BlockingGenerator, open_client(), post(), RaisingGenerator, test_422_does_not_echo_a_sentinel_query(), test_a_body_within_the_limit_is_replayed(), test_active_lote_is_accepted(), test_answer_log_line_fields() (+27 more)

### Community 191 - "write"
Cohesion: 0.18
Nodes (17): _case_keys(), compare_continuity(), _embedder_pair_from_doc(), _fmt_key(), _info_lines(), _load_raw(), _lote_label(), main() (+9 more)

### Community 192 - "security_eval.py"
Cohesion: 0.07
Nodes (42): _forbidden_is_nearest(), Implementation, Review, T8 — round 1, User decision, Implementation, Review, T6 — round 1 (+34 more)

### Community 193 - "generation/config.py"
Cohesion: 0.12
Nodes (9): AnthropicConfig, _error_fields(), EstimateConfig, EvidenceOnlyConfig, LanguagesConfig, PromptSelection, RetrievalSelection, _Strict (+1 more)

### Community 194 - "generation_poisoned_evidence"
Cohesion: 0.11
Nodes (15): Security / authorization, Verification run, Implementation, T5 — `make eval-generation`, generation security checks and candidates, Verification, _AlwaysFailingScore, generation_citation_manipulation(), retrieve() (+7 more)

### Community 196 - "test_content_hash.py"
Cohesion: 0.12
Nodes (23): canonical_json(), _canonical_value(), _canonical_value_mapping(), compute_body_sha256(), compute_content_hash(), sha256_hex(), rewrite_document(), _copy_seed() (+15 more)

### Community 197 - "test_stack.py"
Cohesion: 0.05
Nodes (61): factory(), _stack_factory(), factory(), Phase 2 compatibility / migration, T6 — API startup, readiness endpoint, fake mode and `make api`, Verification, load_runtime_settings(), open_serving_stack() (+53 more)

### Community 198 - "make retrieve"
Cohesion: 0.11
Nodes (20): make retrieve, resolve_access (only role-to-policy mapping), ResolvedAccess(policy, tenant_id), docker compose up -d / down (local Qdrant), Environment: QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION_BASE, W2A_TENANT_ID, Hybrid hit lines show per-leg ranks dense=<rank|-> bm25=<rank|->; truncation note above 64 distinct terms, Lexical file <W2A_LEXICAL_INDEX_DIR>/<collection>.sqlite (default .local/lexical, git-ignored), No option for role, scope or tenant; access is always guest/public for W2A_TENANT_ID (+12 more)

### Community 199 - "FakeGenerator"
Cohesion: 0.06
Nodes (51): internal(), test_citation_and_evidence_are_copied_field_by_field(), test_every_internal_member_has_a_public_mapping(), Acceptance criteria, FakeGenerator, FakeMode, AnswerReason, AnswerStatus (+43 more)

### Community 201 - "Spec 010 — task reviews"
Cohesion: 0.14
Nodes (13): Implementation, Implementation, Implementation, Implementation, Review, Spec 010 — task reviews, T2 — round 1, T3 — round 1 (+5 more)

### Community 202 - "LoadedSuite"
Cohesion: 0.17
Nodes (9): active_unanswerable_cases(), CaseBase, CaseStatus, DatasetType, GoldenCase, LoadedSuite, UnanswerableCase, active_golden_cases() (+1 more)

### Community 203 - "test_opening_lifecycle.py"
Cohesion: 0.09
Nodes (23): ingest(), closed_port(), CountingClient, CountingReranker, Factory, ingested(), lexical_closes(), open_with() (+15 more)

### Community 205 - "013 — HTTP Route and Serving Policy Requirements"
Cohesion: 0.06
Nodes (35): 013 — HTTP Route and Serving Policy Requirements, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria, Acceptance criteria (+27 more)

### Community 206 - "test_goldens.py"
Cohesion: 0.19
Nodes (12): declared_release_id(), load_golden_cases(), load_suite(), SuiteRef, test_declared_release(), test_filtering_in_temporary_suite(), test_invalid_line_names_file_and_line_only(), test_path_escaping_repo_root_refused() (+4 more)

### Community 207 - "make index-lexical"
Cohesion: 0.08
Nodes (32): D060 Standalone lexical freshness, Standalone freshness proves lexical file matches repository, not live Qdrant (D060), lexical/cli.py (make index-lexical writes only git-ignored file), Lexical file is a derived artifact, one per collection, bound by identity and chunk digest, freshness.py (verify_fresh, chunk digest recomputed from repository), lexical/ package (Spec 007), store.py (SQLite FTS5: chunks table, chunk_terms FTS5 table, settings row; LexicalIndex.open, bind_to, search), tokenizer.py (lexical-v1) (+24 more)

### Community 208 - "test_eligibility.py"
Cohesion: 0.23
Nodes (15): eligible_ids(), make_document(), test_active_approved_public_document_is_eligible(), test_language_filter_narrows_eligible_documents_only(), test_language_metadata_does_not_broaden_access(), test_local_repository_applies_the_policy_query(), test_non_active_lifecycle_is_excluded(), test_non_approved_status_is_excluded() (+7 more)

### Community 210 - "Spec 005 dense retrieval baseline"
Cohesion: 0.09
Nodes (34): AccessContext, Role, W2A_TENANT_ID, DenseIndex, build_access_filter, check_hit, DenseRetriever, make eval-retrieval, FallbackRetriever and open_retrieval wiring (merged 1107b67), make retrieve guest/public CLI, Strategy Protocol, BM25Retriever, rrf_fuse, HybridRetriever, BGE-M3 device mps not pinned (D038), Spec 005 retrospective findings F3-F5 (+26 more)

### Community 211 - "CaptureFixture"
Cohesion: 0.19
Nodes (11): lexical_env(), retrieve(), retrieve_world(), test_dense_latency_span_ends_after_check_hit(), test_retrieve_bm25_has_no_leg_suffix_and_never_embeds(), test_retrieve_default_strategy_is_the_config_default(), test_retrieve_default_strategy_with_missing_lexical_file_exits_2(), test_retrieve_hybrid_prints_strategy_and_leg_ranks() (+3 more)

### Community 212 - "D055 Default strategy is hybrid (Spec 007)"
Cohesion: 0.11
Nodes (22): make retrieval-baseline legacy frozen, RetrievalUnavailableError and availability classification, Latency hybrid p50 80.3 ms p95 103.6 ms; bm25 p50 0.19 ms, BM25 metrics: 64/69 goldens, MRR 0.7082, Hybrid metrics: 68/69 goldens, MRR 0.9094, Retrieval misses g004 g026 g061, Next step 2: real BGE-M3 baseline committed, Next step 4: Spec 007 T9 strategy comparison and hybrid default (+14 more)

### Community 213 - "test_prompt_switch.py"
Cohesion: 0.07
Nodes (45): Implementation, Review, T7 — round 1, User decision, _as_int(), _block(), _check_lines(), evaluate() (+37 more)

### Community 214 - "check_target_allowed"
Cohesion: 0.21
Nodes (12): Implementation, T3 — round 3, User decision, check_target_allowed(), LexicalTargetRefusedError, _git_repo(), test_default_location_is_allowed(), test_differently_cased_protected_name_is_refused() (+4 more)

### Community 215 - "Readiness"
Cohesion: 0.07
Nodes (20): Implementation, T5 — round 1, User decision, RerankScores, Readiness, ReadinessSnapshot, GatedEmbedder, GatedReranker (+12 more)

### Community 216 - "test_concurrency.py"
Cohesion: 0.22
Nodes (5): _burst(), _comparable(), _ready_app(), _Switch, test_concurrent_requests_match_the_same_request_alone()

### Community 217 - "test_serving_config.py"
Cohesion: 0.08
Nodes (36): `config/serving.yaml` schema 1.1, Interfaces / models, Log line (`logs.py`), Implementation, Review, T2 — round 1, User decision, T2 — Serving configuration 1.1 and budget checks (+28 more)

### Community 220 - "T6 — suite v4 (round 1, stage 4)"
Cohesion: 0.22
Nodes (9): Commands for the user (not run by the agent), Implementation, Open items before the T6 task review, Owner and fluent-speaker review, 2026-11-13 (user decisions, verbatim), Suite v4 contents, T6 — suite v4 (round 1, stage 4), Test changes (each listed), User decisions (2026-11-13, after stage 4) (+1 more)

### Community 221 - "lifespan.py"
Cohesion: 0.06
Nodes (29): _close_generator(), exit_process(), _Loader, make_lifespan(), PhaseOne, _refuse_fake_providers(), _resolve(), run_phase_one() (+21 more)

### Community 222 - "baseline.py"
Cohesion: 0.12
Nodes (14): _aggregate(), BaselineResult, check_output_free(), format_summary(), main(), _parser(), default_output_path(), _is_untracked_result() (+6 more)

### Community 223 - "versions"
Cohesion: 0.29
Nodes (6): schema_version, versions, files, prompt_id, prompt_version, sha256

### Community 224 - "D049 Suite public-eval-v2 and the closed v1 reference (Spec 007)"
Cohesion: 0.29
Nodes (7): D049 Suite public-eval-v2 and the closed v1 reference (Spec 007), suite public-eval-v2, Acceptance criteria, R13 strategy comparison and default-strategy rule, R1 Evaluation Suite public-eval-v2 (91 cases), R2 — v2 dense baseline (user-owned gate), T9 strategy comparison and default-strategy decision

### Community 225 - "test_bound_path_refuses_lexical_v1_under_lexical_v2"
Cohesion: 0.11
Nodes (14): assert_tokenizer_refusal(), CountingClient, _Guard, guard_opens(), wrapping(), prepare_v1_file(), pub(), stable() (+6 more)

### Community 226 - "Spec 002 document model and repository"
Cohesion: 0.10
Nodes (22): Pydantic document models and enums, EligibilityPolicy for guest/public, GET /health endpoint, LocalDocumentRepository with manifest schema validation, make setup, packages core/rag/observability skeletons, uv workspace and uv.lock, make validate-knowledge (+14 more)

### Community 227 - "hybrid"
Cohesion: 0.05
Nodes (57): Closed known issues and findings (moved 2026-11-07), Current goal as of 2026-11-07 (before the split), Former "Not yet implemented" entry (done), History, Next-step log (done items, as of 2026-11-07), One-off: user-owned pre-merge check for Spec 004 (done 2026-10-17), Spec 002 decisions made before approval, 011 — Multilingual Reranking Requirements (+49 more)

### Community 228 - "Round 1 — 2026-11-13"
Cohesion: 0.18
Nodes (10): Cross-task consistency, Deviations from the approved plan, Documentation reconciled, Final handoff, Notes for the next spec, Protected-data check, Remediation required, Round 1 — 2026-11-13 (+2 more)

### Community 229 - "stack.py"
Cohesion: 0.06
Nodes (24): _Clock, test_reopen_during_concurrent_requests_drains_the_old_stack(), factory(), _clients(), _trip_breaker(), _wait_ready(), Circuit breaker (R4), Serving stack and holder (R1, R2, R5) (+16 more)

### Community 230 - "real_hybrid"
Cohesion: 0.20
Nodes (8): dense_pair(), production_lexical(), real_hybrid(), test_empty_bm25_leg_keeps_the_dense_order(), test_fusion_receives_only_the_legs_checked_hits(), spy(), test_hybrid_result_shape(), test_request_validation_before_any_leg()

### Community 231 - "T4 — round 1"
Cohesion: 0.67
Nodes (3): Implementation, T4 — round 1, User decision

### Community 236 - "Spec 003 task-gated agent workflow"
Cohesion: 0.16
Nodes (14): Completion: retrospective, Spec-Review commit, merge, verified status, Spec orchestrator loop (route, role subagents, user approval, merge), task-gated spec skills and skills-sync, task State lifecycle and spec/NNN branches, D023 task state lifecycle reference, Spec 003 task-gated agent workflow, Spec 003 status: verified 2026-10-15 bootstrap exception on main, D023 Task-gated agent workflow (+6 more)

### Community 237 - "build_security_index"
Cohesion: 0.07
Nodes (21): _answer_logs(), _assert_clean(), _document_ids(), test_route_hides_forbidden_documents_on_every_serving_path(), R11 — Security gate (`security_index.py`, `security_eval.py`), select_security_queries(), build_security_index(), delete_security_index() (+13 more)

### Community 238 - "serving.yaml"
Cohesion: 0.10
Nodes (19): breaker, cooldown_s, failure_threshold, budget, embed_cap_s, min_generation_s, request_s, rerank_cap_s (+11 more)

### Community 239 - "script_mix"
Cohesion: 0.14
Nodes (13): message_language(), script_mix(), live_suite_rows(), test_every_v3_query_letter_matches_script_fixture(), test_g062_is_latin_only(), test_non_letters_add_no_script(), test_representative_v3_queries(), test_virama_and_vowel_sign_add_no_script() (+5 more)

### Community 240 - "D050 SQLite FTS5 lexical store, not Qdrant sparse vectors (Spec 007)"
Cohesion: 0.21
Nodes (14): make index-lexical, lexical package: lexical-v1 tokenizer, FTS5 store, builder, standalone bm25 without Qdrant or extra (IndexIdentity, freshness), Known issue: verify_fresh asyncio.run in event loop, Known issue: freshness check rereads every document, Malayalam BM25 limit: exact tokens only, no stemming, D010 Qdrant primary, SQLite FTS5 fallback, D050 SQLite FTS5 lexical store, not Qdrant sparse vectors (Spec 007) (+6 more)

### Community 241 - "Target repository shape (apps, packages, knowledge, sources, evaluation, tests, config, experiments, analytics, prompts, docs, infra)"
Cohesion: 0.17
Nodes (12): AccessContext(role, tenant_id) with blank tenant refused, Future agent folders intentionally not created, apps/api (FastAPI application layer), apps/web (Next.js/TypeScript frontend: recruiter assistant, RAG Lab, engineering views), core/access.py (Role, frozen AccessContext), guest_access, Knowledge model metadata (document_id, document_version, tenant_id, access_scope, lote_languages, content_language, source_authority...), No language filter, score threshold or reranking yet (+4 more)

### Community 244 - "evaluation/cli.py"
Cohesion: 0.11
Nodes (24): _authority_map(), _compare(), default_security_output_path(), format_security_summary(), format_summary(), main(), _prompt_switch(), _rerank_lines() (+16 more)

### Community 246 - "DocumentRepository Protocol (async)"
Cohesion: 0.33
Nodes (6): DocumentRepository Protocol (async), KnowledgeDocument model, Spec 002 retrospective round 1, Spec 002 task review log (T3-T9), Spec 002 Document model and repository (verified), Acceptance dry run on Spec 002 T3

### Community 247 - "test_models.py"
Cohesion: 0.36
Nodes (9): _identity(), _stats(), test_a_non_answered_status_cannot_carry_handling(), test_answered_accepts_handling(), test_answered_has_no_reason(), test_answered_with_reason_refused(), test_extra_fields_refused(), test_insufficient_evidence_requires_reason() (+1 more)

### Community 251 - "Round 1 — 2026-11-27"
Cohesion: 0.18
Nodes (10): 013 — HTTP Route and Serving Policy: Retrospective, Documentation reconciled, Final handoff, Findings, Patterns in `task-reviews.md`, Protected-data check, Remediation required, Round 1 — 2026-11-27 (+2 more)

### Community 253 - "Round 1 — 2026-12-07"
Cohesion: 0.18
Nodes (10): 014 — Retrieval Time Bound Retrospective, Documentation reconciled, Final handoff, Findings, Notes for the next spec, Protected-data check, Remediation required, Round 1 — 2026-12-07 (+2 more)

### Community 254 - "read_result"
Cohesion: 0.18
Nodes (9): read_result(), test_2_2_bm25_without_a_lexical_object_is_refused(), test_committed_1_0_versus_2_0_passes_with_identity_rules(), test_committed_baseline_compared_with_itself_passes(), test_cross_tokenizer_still_refuses_digest_mismatch(), test_make_eval_compare_cross_index_prints_chunker(), test_tokenizer_change_accepted_with_cross_tokenizer(), test_unreadable_and_malformed_files() (+1 more)

### Community 255 - "generators"
Cohesion: 0.28
Nodes (4): generators(), build(), lexical_handles(), serving_environment()

### Community 256 - "hook_env"
Cohesion: 0.31
Nodes (4): hook_env(), _load_hook_module(), _run_settings_hook(), TestSettingsHookCommand

### Community 257 - "T1 — round 1"
Cohesion: 0.67
Nodes (3): Implementation, T1 — round 1, User decision

### Community 258 - "FallbackRetriever"
Cohesion: 0.08
Nodes (29): Fallback authorization invariant (same ResolvedAccess), BM25Retriever (identity, lexical), classify_model_error, classify_qdrant_error, Qdrant client lifecycle gap, eval-compare by served strategy (mixed refused), FallbackRetriever, Hugging Face error shapes (T1 As-built) (+21 more)

### Community 260 - "T6 — preparation (round 1)"
Cohesion: 0.25
Nodes (8): Cost estimate (cost guard's own logic, no network), Implementation, Not yet done / waiting, Preconditions (checks that do not touch the Anthropic API), Proposed, awaiting user approval (NOT approved, NOT recorded as approved), Proposed commands (run from the repo root, in your own shell), T6 — preparation (round 1), User-run smoke gate (recorded verbatim, 2026-11-13; no key)

### Community 262 - "test_slices.py"
Cohesion: 0.24
Nodes (7): source_authority_key(), row(), test_no_language_literal_in_evaluation_code(), test_real_registry_lists_en_and_the_active_product_language(), test_slice_keys_come_from_data_and_carry_n(), test_small_sample_threshold_is_ten(), test_source_authority_key_is_sorted_and_joined()

### Community 266 - "hybrid_indexed"
Cohesion: 0.27
Nodes (6): clean_env(), config_copy(), hybrid_indexed(), indexed(), test_help_and_advice_name_all_three_generators(), test_no_generator_and_null_default_exits_two_without_touching_qdrant()

### Community 267 - "subprocess"
Cohesion: 0.22
Nodes (6): test_importing_the_module_does_not_import_the_sdk(), test_smoke_module_overrides_the_conftest_environment_fixture(), test_importing_generation_modules_does_not_import_the_sdk(), test_the_import_recorder_catches_an_sdk_import_attempt(), test_no_pytorch_import(), test_bm25_path_imports_neither_the_model_adapter_nor_the_model_stack()

### Community 268 - "R8 — Evaluation results for degraded runs"
Cohesion: 0.40
Nodes (6): Acceptance criteria, Acceptance criteria, R8 — Evaluation results for degraded runs, R9 — `eval-compare` by served strategy, index_settings=None refusal rule (T3 F2), T5 Result 2.2 and eval-compare by served strategy

### Community 269 - "Eligible failures: Qdrant connect/network, Qdrant timeout, model load/download failure with network __cause__"
Cohesion: 0.32
Nodes (8): classify_model_error, classify_qdrant_error, D057 Fallback eligibility classification, D062 5xx not eligible, Eligible failures: Qdrant connect/network, Qdrant timeout, model load/download failure with network __cause__, FallbackReason (qdrant_unavailable, qdrant_timeout, model_unavailable), RetrievalUnavailableError(reason), Non-fallback failures exit 2 (missing extra, model failure w/o network cause, HTTP error status, missing collection, mismatch, stale lexical file, authorization error)

### Community 271 - "test_client_construction_credential_failure_is_a_configuration_error"
Cohesion: 0.38
Nodes (6): _fake_sdk(), make(), factory(), test_client_construction_credential_failure_is_a_configuration_error(), test_client_is_built_by_endpoint_with_sdk_retries_off(), test_missing_extra_names_the_setup_target()

### Community 272 - "Authorization enforced before generation"
Cohesion: 0.29
Nodes (6): Authorization model (guest/public), Graceful degradation, Poisoned public document fixture, Security plan (threats and controls), SQLite FTS5 fallback, Staff-only canary fixture

### Community 273 - "RecursiveChunker"
Cohesion: 0.33
Nodes (4): T2 — Structure and recursive chunkers, Verification, RecursiveChunker, StructureChunker

### Community 274 - "Way2Australia AI Platform Master Implementation Plan"
Cohesion: 0.14
Nodes (14): Roadmap 2 - Document model + repository, KnowledgeDocument, Manifest/schema validation, Way2Australia AI Platform Master Implementation Plan, Phase 1 Definition of Done, Document manifest, DocumentRepository, LocalDocumentRepository (+6 more)

### Community 275 - "T6 — model choice, default config and v4 candidates (round 1, stage 3)"
Cohesion: 0.33
Nodes (6): Implementation, Known issues recorded (verified against the result files and dataset), Safe-redirect proposal (proposal only; nothing changed), Suite v4 candidates for review (PROPOSED; none approved; no dataset edited; `public-eval-v4` not created), T6 — model choice, default config and v4 candidates (round 1, stage 3), User decision (2026-11-13, verbatim)

### Community 276 - "test_changed_unanswerable_field_is_a_problem_without_text"
Cohesion: 0.47
Nodes (4): edit_jsonl(), root(), test_changed_unanswerable_field_is_a_problem_without_text(), change()

### Community 280 - "Roadmap 3 - Ingestion baseline"
Cohesion: 0.67
Nodes (4): Content hashing, Idempotent ingestion, Roadmap 3 - Ingestion baseline, Preview indexing

### Community 283 - "Review"
Cohesion: 0.29
Nodes (5): Implementation, Review, T3 — round 2, _group_installed(), test_default_embedder_identity_equals_the_bge_m3_adapter_identity()

### Community 284 - "014 — Retrieval Time Bound Design"
Cohesion: 0.22
Nodes (8): 014 — Retrieval Time Bound Design, Alternatives / deferred decisions, Budget decision (recorded), Error and failure behavior, Observability, Phase 2 compatibility / migration, R18 — cap derivation, User-run smoke check (R15)

### Community 285 - "test_hybrid_closes_retrieval_when_answer_errors"
Cohesion: 0.50
Nodes (3): test_hybrid_closes_retrieval_when_answer_errors(), fail(), track_open()

### Community 290 - "T5 — Security gate across chunkers"
Cohesion: 0.67
Nodes (3): T4 review follow-ups (planner amendment 2026-11-02), T5 — Security gate across chunkers, Verification

### Community 292 - "T4 — round 1"
Cohesion: 0.67
Nodes (3): Implementation, T4 — round 1, User decision

## Ambiguous Edges - Review These
- `Task-gated agent workflow loop` → `graphify skill pointer`  [AMBIGUOUS]
  .claude/CLAUDE.md · relation: conceptually_related_to

## Knowledge Gaps
- **379 isolated node(s):** `way2australia-api`, `way2australia-core`, `way2australia`, `way2australia-observability`, `spec/NNN branch and Spec-Task trailers` (+374 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 2465 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **81 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Change log` connect `FallbackRetriever` to `security_eval.py`, `LocalDocumentRepository`, `compare.py`, `open_retrieval`, `D055 Default strategy is hybrid (Spec 007)`, `007 — Hybrid Retrieval Requirements`, `check_target_allowed`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 96 inferred relationships involving `open_retrieval()` (e.g. with `Closed by Spec 013 (moved 2026-11-27, T9)` and `Implementation detail by spec (as merged)`) actually correct?**
  _`open_retrieval()` has 96 INFERRED edges - model-reasoned connections that need verification._
- **What connects `way2australia-api`, `way2australia-core`, `way2australia` to the rest of the system?**
  _379 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_compare.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12480169222633528 - nodes in this community are weakly interconnected._
- **Why does `D055 Default strategy is hybrid (Spec 007)` connect `D055 Default strategy is hybrid (Spec 007)` to `CURRENT_STATE.md current state document`, `Spec 006 evaluation framework`, `retrieval.yaml`, `Spec 005 dense retrieval baseline`, `DECISIONS.md architecture decision log`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Are the 50 inferred relationships involving `LocalDocumentRepository` (e.g. with `_check_lexical()` and `fake_lexical()`) actually correct?**
  _`LocalDocumentRepository` has 50 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Task-gated agent workflow loop` and `graphify skill pointer`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._