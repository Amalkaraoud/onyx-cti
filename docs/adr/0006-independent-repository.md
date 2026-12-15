# ADR 0006: An independent repository with a clean history

Date: 2026-12-15. Status: accepted.

## Context

This project grows out of earlier academic and professional work whose
repository contains material that is not mine alone to publish. A public
showcase needs a history in which every file can be published and every commit
is signed.

## Decision

- ONYX CTI Community starts from a new, independent repository. Its code was
  written for this edition or rewritten from my own earlier work; it contains no
  document, data or configuration belonging to a third party.
- Every commit is signed by the author from the first commit.
- The code is released under the Apache License 2.0. Third-party data keeps its
  own terms, listed in `NOTICE` and [data sources](../data-sources.md).

## Consequences

- The public history starts at version 1.0.0; earlier history stays private.
- Anyone can reuse the code under Apache-2.0 while the data attributions stay with
  their owners.
