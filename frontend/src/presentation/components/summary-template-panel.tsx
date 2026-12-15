import { useId } from "react";
import { DEFAULT_SUMMARY_TEMPLATE } from "@/domain/models";
import { Button } from "@/presentation/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/presentation/components/ui/card";
import { Label } from "@/presentation/components/ui/label";
import { Textarea } from "@/presentation/components/ui/textarea";

const _MAX_TEMPLATE_LENGTH = 2000;

interface SummaryTemplatePanelProps {
  readonly template: string;
  readonly onTemplateChange: (template: string) => void;
  readonly isDisabled: boolean;
}

export function SummaryTemplatePanel({
  template,
  onTemplateChange,
  isDisabled,
}: SummaryTemplatePanelProps): React.JSX.Element {
  const templateId = useId();
  const descriptionId = useId();
  const helpId = useId();

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>
            <Label htmlFor={templateId}>Summary template</Label>
          </h2>
        </CardTitle>
        <CardDescription id={descriptionId}>
          Choose the headings, level of detail, and topics to emphasize. This guides your summary,
          not EKKO's underlying instructions.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Textarea
          aria-describedby={`${descriptionId} ${helpId}`}
          className="min-h-96 resize-y font-mono text-sm"
          disabled={isDisabled}
          id={templateId}
          maxLength={_MAX_TEMPLATE_LENGTH}
          onChange={(event) => onTemplateChange(event.target.value)}
          placeholder={DEFAULT_SUMMARY_TEMPLATE}
          value={template}
        />
        <p className="mt-3 text-xs leading-relaxed text-muted-foreground" id={helpId}>
          Leave blank to use the default. Up to 2,000 characters. Locked while recording or
          summarizing.
        </p>
      </CardContent>
      <CardFooter className="justify-end border-t pt-4">
        <Button
          disabled={isDisabled || template === DEFAULT_SUMMARY_TEMPLATE}
          onClick={() => onTemplateChange(DEFAULT_SUMMARY_TEMPLATE)}
          type="button"
          variant="outline"
        >
          Reset to default
        </Button>
      </CardFooter>
    </Card>
  );
}
