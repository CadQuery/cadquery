Debugging CadQuery Scripts
==========================

When a CadQuery script produces unexpected geometry or fails during a boolean
operation, you can inspect intermediate shapes using:

1. **``debug(obj)``** — Highlights an intermediate ``Workplane`` or ``Shape``
   in red inside CQ-editor without stopping execution.
2. **``show_object(obj, name="step")``** — Renders named intermediate objects
   so you can toggle visibility per step.
3. **``print(obj.val().isValid())``** — Checks whether a BRep solid is valid
   before passing it to ``union()`` or ``cut()``.
4. **Python ``pdb`` / VS Code** — Set breakpoints in your script and inspect
   ``obj.vals()`` or ``obj.edges().vals()`` interactively.
