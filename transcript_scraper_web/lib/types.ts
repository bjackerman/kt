export type ProgressState = {
  done: number;
  total: number;
};

export type TranscriptRow = {
  transcript_row_id?: number;
  episode_number: number | null;
  episode_title: string | null;
  youtube_video_id: string | null;
  minute_index: number;
  start_seconds: number | null;
  duration_seconds: number | null;
  text: string;
  scraped_at?: string;
};
