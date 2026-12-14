import type { Meta, StoryObj } from "@storybook/react-vite";
import { fn } from "storybook/test";
import { DEFAULT_SUMMARY_TEMPLATE } from "@/domain/models";
import { SummaryTemplatePanel } from "@/presentation/components/summary-template-panel";

const meta = {
  title: "Components/SummaryTemplatePanel",
  component: SummaryTemplatePanel,
  args: {
    template: DEFAULT_SUMMARY_TEMPLATE,
    onTemplateChange: fn(),
    isDisabled: false,
  },
} satisfies Meta<typeof SummaryTemplatePanel>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Empty: Story = {
  args: { template: "" },
};

export const WithTemplate: Story = {
  args: {
    template: "Summarize the following points:\n- Key takeaways\n- Action items\n- Timeline",
  },
};

export const Disabled: Story = {
  args: {
    template: "Template is frozen during recording",
    isDisabled: true,
  },
};
