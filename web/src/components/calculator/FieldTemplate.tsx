// web/src/components/calculator/FieldTemplate.tsx
// One field of the calculator's form, from the kit (Phase 7 Step 7; ADR-0015
// decision 3; the website review's finding 31): its label, its control, what
// it means, its errors and its help, each in a type of its own. The form
// theme's template set the label, the description and the help within two
// pixels and one weight of each other; here a label is words in the label's
// step, firm and small, what a field means and how to fill it are long text,
// regular and quiet, and what is typed is a value (the control's own step,
// src/styles/kit.css). RJSF's field template, without the rename-a-property
// row no model's schema asks for. The label keeps its `for`, the description
// and the help their ids, so a control is still named and described by them.
import { getUiOptions, type FieldTemplateProps } from "@rjsf/utils";

export default function FieldTemplate({
  id,
  children,
  classNames,
  description,
  displayLabel,
  errors,
  help,
  hidden,
  label,
  rawDescription,
  rawErrors = [],
  required,
  uiSchema,
}: FieldTemplateProps) {
  if (hidden) return <div className="hidden">{children}</div>;
  // A checkbox carries its own label and description, beside its box.
  const labelled = displayLabel && getUiOptions(uiSchema).widget !== "checkbox";
  const invalid = rawErrors.length > 0;
  return (
    <div className={classNames}>
      <div className="flex flex-col gap-1.5" data-field="">
        {labelled && (
          <label className={invalid ? "type-label text-destructive" : "type-label"} htmlFor={id}>
            {label}
            {required ? "*" : null}
          </label>
        )}
        {children}
        {labelled && rawDescription && <span className="note">{description}</span>}
        {errors}
        {help}
      </div>
    </div>
  );
}
