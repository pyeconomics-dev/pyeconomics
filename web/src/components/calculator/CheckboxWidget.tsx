// web/src/components/calculator/CheckboxWidget.tsx
// The calculator's checkbox, from the kit (Phase 7 Step 7; ADR-0015 decision
// 9): a native checkbox inside its label, the kit's `choice`, so the whole row
// answers a press and is a primary control's target; the form theme drew a
// sixteen-pixel button beside a separate label. As with the select
// (SelectWidget.tsx), the browser's own control works with the keyboard and a
// screen reader as browsers make it work. What the field means stands over it,
// as the theme had it.
import {
  ariaDescribedByIds,
  descriptionId,
  getTemplate,
  labelValue,
  schemaRequiresTrueValue,
  type WidgetProps,
} from "@rjsf/utils";

export default function CheckboxWidget({
  id,
  htmlName,
  value,
  disabled,
  readonly,
  label,
  hideLabel,
  schema,
  autofocus,
  options,
  onChange,
  onBlur,
  onFocus,
  registry,
  uiSchema,
  required,
}: WidgetProps) {
  // An unchecked box fails the browser's own check, so it is required only where the schema needs `true`.
  const mustBeTrue = schemaRequiresTrueValue(schema) && required;
  const Description = getTemplate("DescriptionFieldTemplate", registry, options);
  const description = options.description ?? schema.description;
  const checked = value === undefined ? false : Boolean(value);
  return (
    <div className="flex flex-col gap-1">
      {!hideLabel && description && (
        <Description id={descriptionId(id)} description={description} schema={schema} uiSchema={uiSchema} registry={registry} />
      )}
      <label className="choice">
        <input
          type="checkbox"
          id={id}
          name={htmlName ?? id}
          checked={checked}
          required={mustBeTrue}
          disabled={disabled || readonly}
          // The form's own choice, for the one field a schema marks.
          // eslint-disable-next-line jsx-a11y-x/no-autofocus
          autoFocus={autofocus}
          aria-describedby={ariaDescribedByIds(id)}
          onChange={(event) => onChange(event.target.checked)}
          onBlur={() => onBlur(id, checked)}
          onFocus={() => onFocus(id, checked)}
        />
        <span>
          {labelValue(label, hideLabel || !label)}
          {!hideLabel && label && mustBeTrue ? <span className="text-destructive"> *</span> : null}
        </span>
      </label>
    </div>
  );
}
