import type { ComponentProps } from "react";

/** Brand mark: sleek professional echo-e in slate on cool light tile with fine edge. */
export function BrandMark(props: ComponentProps<"svg">): React.JSX.Element {
  return (
    <svg
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeLinecap="round"
      viewBox="9 9 46 46"
      xmlns="http://www.w3.org/2000/svg"
      {...props}
    >
      <path d="M13 32h24a12 12 0 1 0-2.8 7.7" strokeWidth={6} />
      <path d="M40.3 19.1a20 20 0 0 1 0 25.8" opacity={0.65} strokeWidth={4} />
      <path d="M46.8 16.1a27 27 0 0 1 0 31.8" opacity={0.35} strokeWidth={4} />
    </svg>
  );
}
