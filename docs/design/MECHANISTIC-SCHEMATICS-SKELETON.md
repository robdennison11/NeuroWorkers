# Schematic block template (copy into new docs)

**Law:** `NeuraWorkers/docs/design/SCHEMATIC-FORMAT-STANDARD.md`  
**Never use bare ` ```text ` for flows or field lists in new work.**

## Flow (required: mermaid + text fallback)

```mermaid
flowchart TD
  stepA["First step"] --> stepB["Second step"]
  stepB --> stepC["Third step"]
```

```text
First step -> Second step -> Third step
```

## Typed shape (use yaml, not text)

```yaml
TypeName:
  field_one: type
  field_two: enum_a | enum_b
```

## Organ schematic interface

### Schematic interface

- **Inputs:** …
- **State:** …
- **Outputs:** …
- **Update triggers:** …

## Tooling contracts (Layer C only)

See `NeuraWorkers/docs/output/DESIGN-OUTPUT-SCHEMATIC.md` for `Signature:` + `def` + Contract + Oracle pattern.
