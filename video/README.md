# KSBio Video Harness

This layer sits between Notion knowledge and paid video generation.

## Purpose

Turn a video brief into a machine-checkable production package before any paid generation starts.

## Core rule

No expensive generation is allowed until the full deterministic previs passes all hard gates.

## Responsibilities

- Notion: product truth, approved claims, brand rules, benchmark learnings, postmortems.
- This repository: authoritative per-video production state, gates, manifests, version history.
- Renderer: build previs/final assembly deterministically.
- Fal or other generators: produce only approved motion assets.

## Pipeline

1. Compile source truth into a manifest.
2. Validate claims, timing, visual-event density, transition continuity, packaging rules and shot acceptance criteria.
3. Render a full placeholder/previs film.
4. Review against benchmark.
5. Lock the manifest.
6. Generate only approved shots.
7. Replace placeholders with accepted assets.
8. Run final QA.
9. Record failures as new permanent rules.

## Hard production gate

`status: production_ready` is valid only when all hard gates pass and a full previs exists.

## Folder structure

- `schema/` machine-readable schema
- `templates/` starter manifests
- `validators/` deterministic checks
- `projects/` one folder per video
- `docs/` operating rules and gate definitions

The production agent executes the locked manifest. It does not improvise the structure after lock.