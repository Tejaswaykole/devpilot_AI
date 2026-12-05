import { Monitor, RefreshCw, Smartphone, Tablet } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { IconButton } from '@components/IconButton';

interface WebPreviewProps {
  htmlContent: string;
  onRuntimeError: (message: string) => void;
}

type ViewportSize = 'desktop' | 'tablet' | 'mobile';

export function WebPreview({ htmlContent, onRuntimeError }: WebPreviewProps) {
  const [viewport, setViewport] = useState<ViewportSize>('desktop');
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      if (event.data?.source === 'devpilot-preview' && event.data?.type === 'error') {
        onRuntimeError(String(event.data.message || 'Preview runtime error'));
      }
    };
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [onRuntimeError]);

  const srcDoc = useMemo(() => {
    const bridge = `<script>
window.addEventListener('error', function(e) {
  parent.postMessage({ source: 'devpilot-preview', type: 'error', message: e.message }, '*');
});
<\/script>`;
    return htmlContent.includes('<head>')
      ? htmlContent.replace('<head>', `<head>${bridge}`)
      : `${bridge}${htmlContent}`;
  }, [htmlContent]);

  const widthClass =
    viewport === 'mobile' ? 'w-[375px]' : viewport === 'tablet' ? 'w-[768px]' : 'w-full';

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-7 shrink-0 items-center justify-between border-b border-light-border px-2 dark:border-dark-border">
        <span className="text-[11px] text-light-secondary-text dark:text-dark-secondary-text">
          Sandboxed Preview (isolated origin)
        </span>
        <div className="flex items-center gap-1">
          <IconButton
            label="Desktop viewport"
            active={viewport === 'desktop'}
            onClick={() => setViewport('desktop')}
          >
            <Monitor className="h-3 w-3" />
          </IconButton>
          <IconButton
            label="Tablet viewport"
            active={viewport === 'tablet'}
            onClick={() => setViewport('tablet')}
          >
            <Tablet className="h-3 w-3" />
          </IconButton>
          <IconButton
            label="Mobile viewport"
            active={viewport === 'mobile'}
            onClick={() => setViewport('mobile')}
          >
            <Smartphone className="h-3 w-3" />
          </IconButton>
          <IconButton label="Refresh preview" onClick={() => setRefreshKey((k) => k + 1)}>
            <RefreshCw className="h-3 w-3" />
          </IconButton>
        </div>
      </div>
      <div className="flex flex-1 justify-center overflow-auto bg-white p-1">
        <iframe
          key={refreshKey}
          title="DevPilot Live Preview"
          sandbox="allow-scripts"
          srcDoc={srcDoc}
          className={`h-full border border-light-border bg-white ${widthClass}`}
        />
      </div>
    </div>
  );
}
