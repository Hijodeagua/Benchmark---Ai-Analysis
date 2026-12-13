# Phase 2 coverage report

Run date: 2026-12-13.

## Launches

- Included launches: 159 (137 backfill, 22 prospective).
- Backfill launches whose day 90 has passed: 137.
- Release date source: {'registry': 132, 'manual_review': 26, 'arena_first_seen': 1}.
- By class: {'flagship': 111, 'mid': 25, 'small': 23} (159 of 159 hand-reviewed).
- By release year: {'2025': 71, '2026': 88}.

## Day-90 coverage by domain (overall scope, backfill launches with day 90 passed)

| Domain | Snapshot available | Model rated in primary | Model rated in any source | Stale snapshot | Contested |
| --- | --- | --- | --- | --- | --- |
| general | 137/137 (100%) | 120 | 124 | 0 | 0 |
| coding | 137/137 (100%) | 129 | 129 | 0 | 0 |
| agentic | 53/137 (39%) | 11 | 37 | 0 | 0 |
| math | 137/137 (100%) | 39 | 120 | 0 | 2 |
| writing | 137/137 (100%) | 120 | 120 | 0 | 0 |
| vision | 137/137 (100%) | 68 | 68 | 0 | 0 |
| open_weights | 137/137 (100%) | 42 | 42 | 0 | 0 |

Unscored domains (no open dated source yet): long_context, price_performance.

## Adoption (OpenRouter)

Skipped: no `OPENROUTER_API_KEY` secret, or the pull failed. T5 claims stay unscored.

## Go / no-go

Rule: every backfill launch has a day-90 tier in at least one source per domain.

Result: **GO**.

- agentic: no source had results yet for 84 launches released 2025-01-20 to 2026-03-05 (accepted under amendment A9: those claims stay unscored)

## Source notes

- arena/text_style_control: 1171699 rows, categories ['chinese', 'coding', 'creative_writing', 'english', 'exclude_ties', 'expert', 'french', 'german', 'hard_prompts', 'hard_prompts_english', 'industry_business_and_management_and_financial_operations', 'industry_entertainment_and_sports_and_media', 'industry_legal_and_government', 'industry_life_and_physical_and_social_science', 'industry_mathematical', 'industry_medicine_and_healthcare', 'industry_software_and_it_services', 'industry_writing_and_literature_and_language', 'instruction_following', 'japanese', 'korean', 'longer_query', 'math', 'multi_turn', 'non_english', 'overall', 'polish', 'russian', 'spanish']
- arena/webdev: 41360 rows, categories ['image_to_webdev', 'overall', 'webdev', 'webdev-html', 'webdev-react']
- arena/vision_style_control: 49800 rows, categories ['captioning', 'chinese', 'creative_writing', 'creative_writing_vision', 'diagram', 'english', 'entity_recognition', 'homework', 'humor', 'ocr', 'overall']
- arena/agent: 3017 rows, categories ['overall']
- arena: 273 leaderboard dates, 2024-08-28 to 2026-12-10
- epoch: files ['adversarial_nli_external.csv', 'aider_polyglot_external.csv', 'ale_bench_external.csv', 'algotune_external.csv', 'apex_agents_external.csv', 'arc_agi_2_external.csv', 'arc_agi_external.csv', 'arc_ai2_external.csv', 'balrog_external.csv', 'bbh_external.csv', 'benchmark_metadata.csv', 'blueprint_bench_2_external.csv', 'bool_q_external.csv', 'btf3_external.csv', 'cad_eval_external.csv', 'chess_puzzles.csv', 'cl_bench_external.csv', 'cl_bench_life_external.csv', 'common_sense_qa_2_external.csv', 'critpt_external.csv', 'critpt_v2_external.csv', 'cursorbench_external.csv', 'cybench_external.csv', 'deepresearchbench_external.csv', 'deepswe_external.csv', 'dtbench_external.csv', 'ebr_bench.csv', 'eci_scores.csv', 'edi_scores.csv', 'enigma_eval_external.csv', 'exploitbench_external.csv', 'fictionlivebench_external.csv', 'forecastbench_external.csv', 'frontiercode_external.csv', 'frontiermath.csv', 'frontiermath_erdos.csv', 'frontiermath_tier_4.csv', 'frontiermath_tier_4_v2.csv', 'frontiermath_tiers_1_3_v2.csv', 'frontierswe_external.csv', 'furniture_assembly.csv', 'gbaeval_external.csv', 'gdp_pdf_external.csv', 'gdpval_external.csv', 'geobench_external.csv', 'gpqa_diamond.csv', 'gsm8k_external.csv', 'gso_external.csv', 'hella_swag_external.csv', 'hle_external.csv', 'lambada_external.csv', 'lech_mazur_writing_external.csv', 'live_bench_external.csv', 'lmca_external.csv', 'math_level_5.csv', 'metr_time_horizons_external.csv', 'mindcube_external.csv', 'mirrorcode.csv', 'mmlu_external.csv', 'model_metadata.csv', 'mystery_game_puzzles.csv', 'open_book_qa_external.csv', 'os_world_external.csv', 'osworld_2_external.csv', 'otis_mock_aime_2024_2025.csv', 'piqa_external.csv', 'posttrainbench_external.csv', 'processed_data_for_eci.csv', 'proofbench_external.csv', 'rli_external.csv', 'scicode_external.csv', 'science_qa_external.csv', 'simplebench_external.csv', 'simpleqa_verified.csv', 'spatialviz_bench_external.csv', 'spireclimb.csv', 'spireclimb_sts1_a20_heart.csv', 'spireclimb_sts2_a10.csv', 'superglue_external.csv', 'surface_evolver_bench_external.csv', 'swe_bench_verified.csv', 'terminalbench_external.csv', 'the_agent_company_external.csv', 'trivia_qa_external.csv', 'vending_bench_2_external.csv', 'video_mme_external.csv', 'vpct_external.csv', 'webdev_arena_external.csv', 'weirdml_external.csv', 'weirdml_v3_external.csv', 'wino_grande_external.csv']
- epoch:swe_bench_verified: swe_bench_verified.csv columns ['Model version', 'mean_score', 'Best score (across scorers)', 'Release date', 'Organization', 'Country', 'Training compute (FLOP)', 'Training compute notes', 'stderr', 'Log viewer', 'Logs', 'Started at', 'id']
- epoch:mirrorcode: mirrorcode.csv columns ['Model version', 'mean_score', 'Best score (across scorers)', 'Release date', 'Organization', 'Country', 'Training compute (FLOP)', 'Training compute notes', 'stderr', 'Log viewer', 'Logs', 'Started at', 'id']
- epoch:frontiermath: frontiermath.csv columns ['Model version', 'mean_score', 'Best score (across scorers)', 'Release date', 'Organization', 'Country', 'Training compute (FLOP)', 'Training compute notes', 'stderr', 'Log viewer', 'Logs', 'Started at', 'id']
- epoch:eci: eci_scores.csv columns ['Model', 'Display name', 'eci', 'eci_ci_low', 'eci_ci_high', 'date', 'Organization', 'Country (of organization)', 'Model accessibility', 'Accessibility group', 'model_versions']
- openrouter: no API key set, adoption outcomes skipped
- overrides: 195 reviewed rows applied; 0 launches not yet reviewed
