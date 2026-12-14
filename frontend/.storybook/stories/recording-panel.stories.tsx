import type { Meta, StoryObj } from "@storybook/react-vite";
import { fn } from "storybook/test";
import type { RecordingState } from "@/domain/models";
import { RecordingPanel } from "@/presentation/components/recording-panel";

const mockRecordingState: RecordingState = {
  isStarting: false,
  isRecording: false,
  isStopping: false,
  transcript: "",
  segments: [],
  audioDeviceUnavailable: false,
  sseDisconnected: false,
  lastError: null,
};

const meta = {
  title: "Components/RecordingPanel",
  component: RecordingPanel,
  args: {
    recordingState: mockRecordingState,
    isSummarizing: false,
    summaryResult: null,
    summaryError: null,
    onRetry: undefined,
    onStartRecording: fn(),
    onStopAndSummarize: fn(),
    onClear: fn(),
  },
} satisfies Meta<typeof RecordingPanel>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Empty: Story = {};

export const WithTranscript: Story = {
  args: {
    recordingState: {
      ...mockRecordingState,
      transcript: "This is a sample transcript that has been captured from the audio.",
    },
  },
};

export const Recording: Story = {
  args: {
    recordingState: {
      ...mockRecordingState,
      isRecording: true,
      transcript: "Anna opened the meeting...",
    },
  },
};

export const AudioDeviceError: Story = {
  args: {
    recordingState: {
      ...mockRecordingState,
      audioDeviceUnavailable: true,
      lastError: "Audio device unavailable",
    },
  },
};
