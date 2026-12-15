import type { Meta, StoryObj } from "@storybook/react-vite";
import { expect, fn } from "storybook/test";
import { ErrorFallback } from "@/presentation/components/error-fallback";

const meta = {
  title: "Features/ErrorFallback",
  component: ErrorFallback,
  parameters: { layout: "fullscreen" },
  args: { error: new Error("Render failed."), resetErrorBoundary: fn() },
} satisfies Meta<typeof ErrorFallback>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ args, canvas, userEvent }) => {
    await userEvent.click(canvas.getByRole("button", { name: "Try again" }));
    await expect(args.resetErrorBoundary).toHaveBeenCalledOnce();
  },
};
