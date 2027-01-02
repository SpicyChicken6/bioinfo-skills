# UI design

## Accepted decisions

<!-- Adapt this section. Record confirmed choices and link the actual implementation. -->

- Main user, task and constraints
- Visual hierarchy, density and responsive layout
- Typography, color roles and spacing tokens
- Component primitives, interaction states and motion
- Theme file and preview route

## Work on a screen

1. State the user action and what success looks like. Inspect the existing
   view, neighboring components, tokens and relevant tests. For a small fix,
   reproduce the issue and stay local.
2. For an open question, consult [design resources](docs/design-resources.md).
   Use the relevant Emil skill when available. Select a principle, turn it into
   a check and choose a comparable interaction. Explain which behavior helps.
   Follow project decisions over reference styling.
3. If alternatives are needed, compare distinct approaches using the same
   representative synthetic data. Keep a proposal separate from an accepted
   choice. For an implementation request, build the smallest complete flow.
4. Exercise the changed states, including loading, empty, error and recovery
   where relevant. Test keyboard and focus, touch, zoom, long labels, contrast
   and reduced motion. Inspect desktop and phone screenshots, fix issues and
   repeat the affected checks. Report any checks that could not run.
5. Keep accepted decisions here with the reason, scope and source of the
   decision. Link the component or token and the check that protects it.
   Preserve past decisions when superseded. Keep speculative ideas separate.

## Theme preview

For design system work, maintain a preview using the real theme, typography,
spacing and representative components in meaningful states. Reuse an existing
route, component explorer or Storybook. Record how to open it and refresh it
when the accepted design changes. For a local fix, verify the affected screen.
