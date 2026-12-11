import type { Meta, StoryObj } from "@storybook/react";
import { Skeleton } from "./skeleton";

const meta = {
  title: "UI/Skeleton",
  component: Skeleton,
  parameters: {
    layout: "centered",
  },
  tags: ["autodocs"],
} satisfies Meta<typeof Skeleton>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  args: {
    className: "w-12 h-12 rounded-full",
  },
};

export const Text: Story = {
  args: {
    className: "w-full h-4",
  },
};

export const Card: Story = {
  render: () => (
    <div className="space-y-3 w-80">
      <Skeleton className="w-full h-10 rounded-lg" />
      <Skeleton className="w-full h-4" />
      <Skeleton className="w-3/4 h-4" />
    </div>
  ),
};
