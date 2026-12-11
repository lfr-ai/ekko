import type { Meta, StoryObj } from "@storybook/react-vite";
import { expect, fn } from "storybook/test";
import { HomePage } from "@/presentation/pages";
import { loadCatalog, summarize } from "./fixtures";

const meta = {
  title: "Pages/HomePage",
  component: HomePage,
  parameters: { layout: "fullscreen" },
  args: { loadCatalog: fn(loadCatalog), summarize: fn(summarize) },
} satisfies Meta<typeof HomePage>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const PromptsTab: Story = {
  play: async ({ canvas, userEvent }) => {
    await userEvent.click(canvas.getByRole("tab", { name: "Prompts" }));
    await expect(await canvas.findByRole("heading", { name: "summary_chunks" })).toBeVisible();
  },
};
