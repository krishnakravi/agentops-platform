type SSECallback<T> = (data: T) => void;

interface SSEOptions {
  onError?: (error: Event) => void;
  onOpen?: () => void;
  reconnectInterval?: number;
  maxRetries?: number;
}

export class SSEClient<T = unknown> {
  private eventSource: EventSource | null = null;
  private url: string;
  private options: SSEOptions;
  private retryCount = 0;
  private callbacks: SSECallback<T>[] = [];

  constructor(url: string, options: SSEOptions = {}) {
    this.url = url;
    this.options = {
      reconnectInterval: 3000,
      maxRetries: 10,
      ...options,
    };
  }

  connect(): void {
    if (typeof window === "undefined") return;

    try {
      this.eventSource = new EventSource(this.url);

      this.eventSource.onopen = () => {
        this.retryCount = 0;
        this.options.onOpen?.();
      };

      this.eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as T;
          this.callbacks.forEach((cb) => cb(data));
        } catch {
          // Ignore parse errors for non-JSON messages
        }
      };

      this.eventSource.onerror = (error) => {
        this.options.onError?.(error);
        this.eventSource?.close();

        if (this.retryCount < (this.options.maxRetries ?? 10)) {
          this.retryCount++;
          setTimeout(() => {
            this.connect();
          }, this.options.reconnectInterval);
        }
      };
    } catch {
      // EventSource not available
    }
  }

  subscribe(callback: SSECallback<T>): () => void {
    this.callbacks.push(callback);
    return () => {
      this.callbacks = this.callbacks.filter((cb) => cb !== callback);
    };
  }

  disconnect(): void {
    this.eventSource?.close();
    this.eventSource = null;
    this.callbacks = [];
  }
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function createActivitySSE() {
  return new SSEClient(`${API_BASE}/api/sse/activity`);
}

export function createAlertsSSE() {
  return new SSEClient(`${API_BASE}/api/sse/alerts`);
}
