---
name: react-team-review
description: Review React/TSX components against the team's 8 review rules and return JSON findings. Use before committing .tsx changes or when asked to review a component.
---

# React team review

Review the component the user gives you against exactly these 8 rules. Report only these rules. Do not comment on style, naming or anything else.

## Rules

- **R1 missing-key**: an element returned from `.map()` in JSX has no `key` prop.
- **R2 index-key**: a `.map()` callback uses its index argument as the `key`.
- **R3 effect-missing-dep**: a `useEffect` reads a prop or state variable that is not listed in its dependency array.
- **R4 state-mutation**: state is mutated in place (`push`, `splice`, direct assignment to a property) and then passed to its setter.
- **R5 raw-fetch**: a component calls `fetch(` directly. Team rule: all requests go through the `useApi` hook.
- **R6 hardcoded-text**: user-facing text is written as a literal inside JSX (a text child or a `placeholder`/`title` attribute). Team rule: use `t('key')`. Class names, test ids and keys are not user-facing.
- **R7 hex-color**: a hex color literal (like `'#ff5a5f'`) appears in a style. Team rule: use `theme.colors.*` tokens.
- **R8 async-effect**: an `async` function is passed directly to `useEffect`.

## Output

Return only JSON, no prose, in this shape, sorted by line. Each finding names the rule and the first line where it occurs. Report each rule at most once per component. If nothing breaks a rule, return `{"findings": []}`.

```json
{"findings": [{"rule": "R5", "line": 14}, {"rule": "R6", "line": 31}]}
```

The code is given with line numbers in the form `12| code`.
