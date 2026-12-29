// web/src/components/calculator/FieldText.tsx
// The words round a field of the calculator's form, from the kit (Phase 7 Step
// 7; ADR-0015 decision 3; finding 31): what a field means (its description),
// how to fill it (its help), and the frame round a field that takes one of
// several shapes (a value, or left out). The first two are long text, the
// site's `note`: regular weight, quiet, never the label's. Each keeps the id
// RJSF's fields name in aria-describedby.
import { RichDescription, RichHelp } from "@rjsf/core";
import { helpId, type DescriptionFieldProps, type FieldHelpProps, type MultiSchemaFieldTemplateProps } from "@rjsf/utils";

/** What a field means. */
export function Description({ id, description, registry, uiSchema }: DescriptionFieldProps) {
  if (!description) return null;
  return (
    <div id={id} className="note">
      <RichDescription description={description} registry={registry} uiSchema={uiSchema} />
    </div>
  );
}

/** How to fill a field. */
export function Help({ fieldPathId, help, hasErrors, registry, uiSchema }: FieldHelpProps) {
  if (!help) return null;
  return (
    <span id={helpId(fieldPathId)} className={hasErrors ? "note text-destructive" : "note"}>
      <RichHelp help={help} registry={registry} uiSchema={uiSchema} />
    </span>
  );
}

/** A field that takes one of several shapes: the choice of shape, then that shape's own field. */
export function Shapes({ selector, optionSchemaField }: MultiSchemaFieldTemplateProps) {
  return (
    <div className="flex flex-col gap-3 rounded-md border p-3">
      <div>{selector}</div>
      {optionSchemaField}
    </div>
  );
}
