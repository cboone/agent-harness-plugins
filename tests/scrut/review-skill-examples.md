# Review skill examples

The fixture extracts the Bash blocks from the shipped documentation. Stub helpers check successful examples. Real preparation helpers check refusal.

## Setup

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash"
```

## Aspect preparation

```scrut
$ "${REVIEW_SKILL_EXAMPLES_BIN}" review-pr-with-codex
prepared directory matched
```

## Direct Codex review

```scrut
$ "${REVIEW_SKILL_EXAMPLES_BIN}" review-until-clean
prepared directory matched
receipt verified
receipt path matched
```

## Anti-patterns review

```scrut
$ "${REVIEW_SKILL_EXAMPLES_BIN}" review-anti-patterns
prepared directory matched
receipt path matched
```

## Comment trimming

```scrut
$ "${REVIEW_SKILL_EXAMPLES_BIN}" trim-comments
prepared directory matched
receipt path matched
```

## Text trimming

```scrut
$ "${REVIEW_SKILL_EXAMPLES_BIN}" trim-text
prepared directory matched
receipt path matched
```

## Preparation refuses a Git temporary root without writing

```scrut
$ for plugin in review-pr-with-codex review-until-clean review-anti-patterns trim-comments trim-text; do
>   "${REVIEW_SKILL_EXAMPLES_BIN}" "${plugin}" refused || exit "$?"
> done
review-pr-with-codex: helper refused the Git temporary root without writing
review-until-clean: helper refused the Git temporary root without writing
review-anti-patterns: helper refused the Git temporary root without writing
trim-comments: helper refused the Git temporary root without writing
trim-text: helper refused the Git temporary root without writing
```

## A failed runner stops receipt consumption

```scrut
$ for plugin in review-until-clean review-anti-patterns trim-comments trim-text; do
>   "${REVIEW_SKILL_EXAMPLES_BIN}" "${plugin}" launch-failed || exit "$?"
> done
prepared directory matched
review-until-clean: receipt launch failure preserved
prepared directory matched
review-anti-patterns: receipt launch failure preserved
prepared directory matched
trim-comments: receipt launch failure preserved
prepared directory matched
trim-text: receipt launch failure preserved
```
