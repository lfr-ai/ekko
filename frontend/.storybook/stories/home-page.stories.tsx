import type { Meta, StoryObj } from "@storybook/react-vite";
import { expect, fn } from "storybook/test";
import { HomePage } from "@/presentation/pages";
import { startRecording, stopRecording, streamRecording, summarizeChunks } from "./fixtures";

const meta = {
  title: "Pages/HomePage",
  component: HomePage,
  parameters: { layout: "fullscreen" },
  args: {
    streamRecording: fn(streamRecording),
    startRecording: fn(startRecording),
    stopRecording: fn(stopRecording),
    summarizeChunks: fn(summarizeChunks),
  },
} satisfies Meta<typeof HomePage>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const TemplateTab: Story = {
  play: async ({ canvas, userEvent }) => {
    await userEvent.click(canvas.getByRole("tab", { name: "Summary template" }));
    await expect(await canvas.findByRole("textbox", { name: "Summary template" })).toBeVisible();
  },
};
