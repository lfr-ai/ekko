import type { Meta, StoryObj } from "@storybook/react";
import { BrandMark } from "./brand-mark";

const meta = {
  title: "Brand/BrandMark",
  component: BrandMark,
  parameters: {
    layout: "centered",
  },
  tags: ["autodocs"],
  args: {
    className: "size-16",
  },
} satisfies Meta<typeof BrandMark>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const OnPrimaryTile: Story = {
  render: (args) => (
    <span className="flex aspect-square size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
      <BrandMark {...args} className="size-5" />
    </span>
  ),
};
