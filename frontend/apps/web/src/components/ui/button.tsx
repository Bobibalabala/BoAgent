import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/shared/utils/cn"

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-[12px] text-sm font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/70 disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        // C 方案主按钮：teal→cyan 发光渐变
        default:
          "h-10 bg-gradient-to-br from-primary to-[var(--cyan)] text-[#04141a] shadow-[0_0_0_1px_color-mix(in_srgb,var(--teal)_30%,transparent),0_8px_24px_-8px_color-mix(in_srgb,var(--teal)_60%,transparent)] hover:-translate-y-px hover:shadow-[0_0_0_1px_color-mix(in_srgb,var(--teal)_50%,transparent),0_12px_28px_-8px_color-mix(in_srgb,var(--teal)_70%,transparent)]",
        destructive:
          "h-10 bg-destructive text-destructive-foreground shadow-sm hover:bg-destructive/90",
        outline:
          "h-10 border border-[var(--glass-border)] bg-[var(--glass)] text-foreground backdrop-blur-md hover:border-[var(--glass-border-hi)] hover:bg-[var(--glass-strong)]",
        secondary:
          "h-10 bg-secondary text-secondary-foreground shadow-sm hover:bg-secondary/80",
        // C 方案幽灵按钮：玻璃面板
        ghost:
          "h-10 border border-[var(--glass-border)] bg-[var(--glass)] text-foreground backdrop-blur-md hover:border-[var(--glass-border-hi)] hover:bg-[var(--glass-strong)]",
        link: "text-primary underline-offset-4 hover:underline",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-8 rounded-[10px] px-3 text-xs",
        lg: "h-10 rounded-[12px] px-8",
        icon: "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button"
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    )
  }
)
Button.displayName = "Button"

export { Button, buttonVariants }
