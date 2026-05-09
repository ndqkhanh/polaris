"""RetrievedTokenMask — Search-R1 token-mask spec (P39).

Search-R1's load-bearing trick: tokens that came from the search
*result* (retrieved spans) are masked out of the policy-gradient loss.
Without the mask, the policy learns to imitate the retriever's output
rather than reasoning over it.

This module ships the mask *spec* — what the trainer needs to build a
boolean mask aligned with the rollout token sequence. Wrap your
trainer's mask builder around :class:`RetrievedTokenMask`.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedTokenMask:
    """Per-token mask spec. ``True`` = include in loss; ``False`` = mask.

    Length must equal the rollout's tokenised sequence length.
    """

    mask: tuple[bool, ...]

    @property
    def length(self) -> int:
        return len(self.mask)

    @property
    def included_count(self) -> int:
        return sum(1 for b in self.mask if b)

    @property
    def excluded_count(self) -> int:
        return sum(1 for b in self.mask if not b)

    @classmethod
    def from_spans(
        cls,
        *,
        sequence_length: int,
        retrieved_spans: tuple[tuple[int, int], ...],
    ) -> "RetrievedTokenMask":
        """Build a mask from ``[(start_inclusive, end_exclusive), ...]`` spans.

        Spans MUST be inside ``[0, sequence_length)`` and non-overlapping.
        Validation raises ``ValueError`` so a buggy span index does not
        silently produce a wrong mask.
        """
        if sequence_length < 0:
            raise ValueError("sequence_length must be non-negative")
        mask = [True] * sequence_length
        last_end = -1
        for start, end in retrieved_spans:
            if not (0 <= start < end <= sequence_length):
                raise ValueError(
                    f"span ({start}, {end}) out of bounds for length {sequence_length}"
                )
            if start < last_end:
                raise ValueError(
                    f"spans must be non-overlapping; span ({start}, {end}) "
                    f"overlaps prior end {last_end}"
                )
            for i in range(start, end):
                mask[i] = False
            last_end = end
        return cls(mask=tuple(mask))


__all__ = ["RetrievedTokenMask"]
