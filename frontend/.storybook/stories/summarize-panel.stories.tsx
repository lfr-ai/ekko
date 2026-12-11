import type { Meta, StoryContext, StoryObj } from "@storybook/react-vite";
import { expect, fn } from "storybook/test";
import { SummarizePanel } from "@/presentation/components/summarize-panel";
import { fail, neverResolve, SAMPLE_TRANSCRIPT, summarize } from "./fixtures";

const meta = {
  title: "Features/SummarizePanel",
  component: SummarizePanel,
  parameters: { layout: "padded" },
  args: { summarize: fn(summarize) },
} satisfies Meta<typeof SummarizePanel>;

export default meta;
type Story = StoryObj<typeof meta>;

async function _submitTranscript({ canvas, userEvent }: StoryContext): Promise<void> {
  await userEvent.type(canvas.getByLabelText("Transcript"), SAMPLE_TRANSCRIPT);
  await userEvent.click(canvas.getByRole("button", { name: "Summarize" }));
}

export const Idle: Story = {};

export const Summarized: Story = {
  play: async (context) => {
    await _submitTranscript(context);
    await expect(await context.canvas.findByRole("button", { name: "Copy summary" })).toBeVisible();
    await expect(context.args.summarize).toHaveBeenCalledOnce();
  },
};

export const Summarizing: Story = {
  args: { summarize: fn(neverResolve) },
  play: async (context) => {
    await _submitTranscript(context);
    await expect(await context.canvas.findByRole("status")).toHaveTextContent("Summarizing");
  },
};

export const Failed: Story = {
  args: { summarize: fn(fail) },
  play: async (context) => {
    await _submitTranscript(context);
    await expect(await context.canvas.findByRole("alert")).toHaveTextContent("Summary failed");
  },
};
