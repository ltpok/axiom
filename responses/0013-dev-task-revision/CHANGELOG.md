# Dev task revision
| ID | Change | Tests old → new |
|---|---|---|
| S01 | Unchanged | 3 → 3 |
| S02 | Unchanged | 3 → 3 |
| S03 | Unchanged | 3 → 3 |
| S05 | Unchanged | 3 → 3 |
| S06 | Clarified contract and added targeted tests. | 3 → 9 |
| S07 | Unchanged | 3 → 3 |
| S08 | Re-rated 3 to 2; no contract change. | 3 → 3 |
| A01 | Clarified contract and added targeted tests. | 3 → 4 |
| A02 | Unchanged | 3 → 3 |
| A05 | Unchanged | 3 → 3 |
| A06 | Clarified empty-list line layout. | 3 → 4 |
| A07 | Clarified empty-list line layout. | 3 → 4 |
| A09 | Clarified empty-list line layout. | 3 → 4 |
| A10 | Unchanged | 3 → 4 |
| D01 | Unchanged | 3 → 3 |
| D03 | Unchanged | 3 → 3 |
| D04 | Unchanged | 3 → 3 |
| D05 | Unchanged | 3 → 3 |
| D06 | Unchanged | 3 → 3 |
| D07 | Clarified name lexical domain. | 3 → 4 |
| D08 | Clarified name lexical domain. | 3 → 4 |
| D10 | Clarified contract and added targeted tests. | 3 → 4 |
| T01 | Bounded entries and clarified tensor module is optional. | 3 → 4 |
| T03 | Bounded entries and clarified tensor module is optional. | 3 → 4 |
| T04 | Bounded entries and clarified tensor module is optional. | 3 → 4 |
| T05 | Bounded entries and clarified tensor module is optional. | 3 → 4 |
| E01 | Clarified contract and added targeted tests. | 3 → 12 |
| E02 | Unchanged | 3 → 4 |
| E04 | Clarified contract and added targeted tests. | 3 → 10 |
| E05 | Clarified contract and added targeted tests. | 3 → 9 |

## Decisions
D01 retained as an easy anchor; D05 exercises tagged events. E05 generics flag removed because a concrete integer stack suffices. S06 rejects leading zeros to make the encoding canonical, not to work around either language.
Python benchmark solutions must use CPython 3.12 standard library only, no NumPy.
Held-out was not opened or used. Expected outputs were specified independently of the reference implementation.
