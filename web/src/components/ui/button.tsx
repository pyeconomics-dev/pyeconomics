// web/src/components/ui/button.tsx
// The kit's button (Phase 7 Step 7; ADR-0015 decisions 3 and 9): shadcn/ui's
// Button, restyled through the tokens alone. Every size is a primary control's
// target, at least 44 CSS pixels each way and drawn at that size
// (`min-h-target`, src/styles/tokens.css), so a compact layout sets buttons
// closer together and never smaller. Its colours are the theme's tokens in
// light and dark alike: no palette colour, no `dark:` variant and no ring of
// its own (the page's one focus outline, global.css, is the kit's).
// A link that acts as a button takes `buttonVariants()` on the `<a>`, because
// `asChild` does not cross from an Astro page into a React component; the
// class takes the link's underline off itself, and names itself `button`, which
// styles nothing and tells tests/e2e/targets.spec.ts that a link is a control.
// Rendered to static HTML unless a page hydrates it.
import { Slot } from "radix-ui";
import { cva, type VariantProps } from "class-variance-authority";
import type * as React from "react";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "button inline-flex min-h-target min-w-target shrink-0 cursor-pointer items-center justify-center gap-2 rounded-md whitespace-nowrap no-underline transition-control disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground hover:bg-primary-hover",
        outline: "border border-input bg-card text-foreground shadow-xs hover:bg-accent",
        secondary: "bg-secondary text-secondary-foreground hover:bg-accent",
        ghost: "text-foreground hover:bg-accent",
      },
      size: {
        default: "px-4 type-label",
        lg: "min-h-12 px-6 text-base font-semibold",
        icon: "px-0 type-label",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

function Button({
  className,
  variant = "default",
  size = "default",
  asChild = false,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof buttonVariants> & {
    asChild?: boolean;
  }) {
  const Comp = asChild ? Slot.Root : "button";

  return (
    <Comp
      data-slot="button"
      data-variant={variant}
      data-size={size}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  );
}

export { Button, buttonVariants };
