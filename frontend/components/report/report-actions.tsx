"use client";

import { Check, Download, Link2, RefreshCw } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

interface ReportActionsProps {
  reportId: string;
  query: string;
  onRefresh: () => void;
  refreshing: boolean;
}

export function ReportActions({ reportId, query, onRefresh, refreshing }: ReportActionsProps) {
  const [copied, setCopied] = React.useState(false);

  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="flex flex-wrap gap-2">
      <a href={api.pdfUrl(reportId)} download>
        <Button>
          <Download className="h-4 w-4" />
          Download PDF
        </Button>
      </a>
      <Button variant="outline" onClick={copyLink}>
        {copied ? <Check className="h-4 w-4" /> : <Link2 className="h-4 w-4" />}
        {copied ? "Link copied" : "Copy link"}
      </Button>
      <Button variant="outline" onClick={onRefresh} disabled={refreshing} title={`Re-run for ${query}`}>
        <RefreshCw className={refreshing ? "h-4 w-4 animate-spin" : "h-4 w-4"} />
        {refreshing ? "Re-running" : "Re-run analysis"}
      </Button>
    </div>
  );
}
