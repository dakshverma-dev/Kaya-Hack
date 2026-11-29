# Synthetic project · two data halls

A requires two units of project item C. B requires one. A has the earlier shift. Dedicated rails and other materials for both halls are already verified. The policy chooses the greatest number of complete packages and then favours A. The signed slip lists three kits. J17 at the gate and J17 at rack R1 are the same physical unit. J18 becomes eligible after a legible observation at R2 corroborates the accepted tally. J19 needs its own proof.

| Eligible units | Prior reservation | Expected simultaneous proposal |
| --- | --- | --- |
| None | None | Neither |
| J17 | None | B |
| J17, J18 | None | A |
| J17, J18 | J17 committed to B | B |
| J17, J18, J19 | None | A and B |

Run `python3 fixtures/check_example.py` from the repo root. The script enumerates subsets and accounts for units reserved to another hall. Its inputs are already-verified physical IDs. It does not perform OCR, assess provenance, implement MCP or evaluate blind photos.

**First physical fixture:** make project-local carton labels J17/J18/J19, station cards G1/R1/R2, two material-list rows plus the pre-verified rail rows, a three-unit slip, an accepted-item tally and a shift schedule. Photograph the same J17 at two stations, then take an obscured and readable view at R2. Store source IDs that resolve to the original assets and crops. Keep all blind scenes separate.
