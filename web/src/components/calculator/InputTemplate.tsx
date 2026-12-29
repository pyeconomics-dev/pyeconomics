// web/src/components/calculator/InputTemplate.tsx
// The calculator's text, number and date inputs, from the kit (Phase 7 Step 7;
// ADR-0015 decisions 3 and 9): the kit's `control`, so a field is a primary
// control's target and what is typed in it is set as a value, at a size a
// phone does not zoom in on. RJSF core's base input template, with the site's
// class and without the clear button no model's form asks for.
import { SchemaExamples } from "@rjsf/core";
import { ariaDescribedByIds, examplesId, getInputProps, type BaseInputTemplateProps } from "@rjsf/utils";
import type { ChangeEvent, FocusEvent } from "react";

export default function InputTemplate({
  id,
  htmlName,
  placeholder,
  required,
  readonly,
  disabled,
  type,
  value,
  onChange,
  onChangeOverride,
  onBlur,
  onFocus,
  autofocus,
  options,
  schema,
  rawErrors = [],
  children,
  extraProps,
}: BaseInputTemplateProps) {
  const inputProps = { ...extraProps, ...getInputProps(schema, type, options) };
  const change = ({ target }: ChangeEvent<HTMLInputElement>) => onChange(target.value === "" ? options.emptyValue : target.value);
  const text = typeof value === "string" || typeof value === "number" ? value : "";
  return (
    <div className="flex flex-col">
      <input
        id={id}
        name={htmlName ?? id}
        className="control w-full"
        placeholder={placeholder}
        // The form's own choice, for the one field a schema marks.
        // eslint-disable-next-line jsx-a11y-x/no-autofocus
        autoFocus={autofocus}
        required={required}
        disabled={disabled}
        readOnly={readonly}
        list={schema.examples ? examplesId(id) : undefined}
        {...inputProps}
        value={text}
        aria-invalid={rawErrors.length > 0 ? true : undefined}
        aria-describedby={ariaDescribedByIds(id, !!schema.examples)}
        onChange={onChangeOverride ?? change}
        onBlur={({ target }: FocusEvent<HTMLInputElement>) => onBlur(id, target.value)}
        onFocus={({ target }: FocusEvent<HTMLInputElement>) => onFocus(id, target.value)}
      />
      {children}
      <SchemaExamples id={id} schema={schema} />
    </div>
  );
}
