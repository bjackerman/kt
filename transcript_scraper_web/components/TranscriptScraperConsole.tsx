'use client';

import { useMemo, useState } from 'react';
import {
  Alert,
  Avatar,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Container,
  Divider,
  IconButton,
  LinearProgress,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  ThemeProvider,
  Typography,
  createTheme,
} from '@mui/material';
import MenuRoundedIcon from '@mui/icons-material/MenuRounded';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import PlayCircleRoundedIcon from '@mui/icons-material/PlayCircleRounded';
import StorageRoundedIcon from '@mui/icons-material/StorageRounded';
import DownloadRoundedIcon from '@mui/icons-material/DownloadRounded';
import DarkModeRoundedIcon from '@mui/icons-material/DarkModeRounded';
import { ProgressState, TranscriptRow } from '@/lib/types';

const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: { main: '#5B8CFF' },
    secondary: { main: '#22D3EE' },
    background: {
      default: '#0b1222',
      paper: '#121b2f',
    },
  },
  shape: { borderRadius: 14 },
  typography: {
    fontFamily: 'Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif',
  },
});

const initialProgress: ProgressState = { done: 0, total: 0 };

async function readErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const contentType = response.headers.get('content-type') ?? '';
    if (contentType.includes('application/json')) {
      const payload = (await response.json()) as { error?: string; detail?: string };
      return payload.error ?? payload.detail ?? fallback;
    }
    const raw = (await response.text()).trim();
    return raw || fallback;
  } catch {
    return fallback;
  }
}

function safeCsv(rows: TranscriptRow[]) {
  if (rows.length === 0) return '';
  const columns = Object.keys(rows[0]) as (keyof TranscriptRow)[];
  const escape = (value: unknown) => `"${String(value ?? '').replaceAll('"', '""')}"`;
  const header = columns.join(',');
  const body = rows.map((row) => columns.map((col) => escape(row[col])).join(',')).join('\n');
  return `${header}\n${body}`;
}

export default function TranscriptScraperConsole() {
  const [limit, setLimit] = useState(25);
  const [lang, setLang] = useState('en');
  const [sqlitePath, setSqlitePath] = useState('kill_tony.db');
  const [rowLimit, setRowLimit] = useState(100);

  const [running, setRunning] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [lastError, setLastError] = useState<string | null>(null);
  const [lastCommitCount, setLastCommitCount] = useState<number | null>(null);
  const [progress, setProgress] = useState<ProgressState>(initialProgress);
  const [stagedRows, setStagedRows] = useState<TranscriptRow[]>([]);
  const [tableRows, setTableRows] = useState<TranscriptRow[]>([]);
  const [episodeFilter, setEpisodeFilter] = useState('');

  const filteredStagedRows = useMemo(() => {
    if (!episodeFilter.trim()) return stagedRows;
    const normalized = episodeFilter.trim().toLowerCase();
    return stagedRows.filter((row) => row.episode_title?.toLowerCase().includes(normalized));
  }, [episodeFilter, stagedRows]);

  const progressPercent = progress.total === 0 ? 0 : (progress.done / progress.total) * 100;

  async function startScrape() {
    setRunning(true);
    setLogs([]);
    setLastError(null);
    setLastCommitCount(null);
    setStagedRows([]);
    setProgress(initialProgress);

    try {
      const response = await fetch('/api/scrape/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ limit, lang }),
      });

      if (!response.ok) {
        const message = await readErrorMessage(
          response,
          'Unable to start scrape. Confirm API routes are wired to your Python backend.',
        );
        throw new Error(message);
      }

      const interval = setInterval(async () => {
        const statusResponse = await fetch('/api/scrape/status');
        if (!statusResponse.ok) {
          const message = await readErrorMessage(statusResponse, 'Could not fetch scrape status.');
          setLastError(message);
          setRunning(false);
          clearInterval(interval);
          return;
        }

        const data = await statusResponse.json();
        setLogs(data.logs ?? []);
        setProgress(data.progress ?? initialProgress);

        if (data.error) {
          setLastError(data.error);
          setRunning(false);
          clearInterval(interval);
        }

        if (data.complete) {
          setStagedRows(data.rows ?? []);
          setRunning(false);
          clearInterval(interval);
        }
      }, 1000);
    } catch (error) {
      setRunning(false);
      setLastError(error instanceof Error ? error.message : 'Unexpected start error');
    }
  }

  async function commitRows() {
    const response = await fetch('/api/scrape/commit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sqlitePath }),
    });

    if (!response.ok) {
      const message = await readErrorMessage(response, 'Commit failed. Check backend route implementation.');
      setLastError(message);
      return;
    }

    const data = await response.json();
    setLastCommitCount(data.inserted ?? 0);
  }

  async function refreshDatastore() {
    const response = await fetch('/api/datastore/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sqlitePath, rowLimit }),
    });

    if (!response.ok) {
      const message = await readErrorMessage(response, 'Datastore query failed.');
      setLastError(message);
      return;
    }

    const data = await response.json();
    setTableRows(data.rows ?? []);
  }

  const stagedCsvHref = useMemo(() => {
    const csv = safeCsv(filteredStagedRows);
    return `data:text/csv;charset=utf-8,${encodeURIComponent(csv)}`;
  }, [filteredStagedRows]);

  return (
    <ThemeProvider theme={theme}>
      <Container maxWidth="xl" className="space-y-5">
        <Card sx={{ background: 'rgba(18, 27, 47, 0.78)', backdropFilter: 'blur(8px)', border: '1px solid #1f2a44' }}>
          <CardContent className="!p-4 md:!p-5">
            <Stack direction="row" alignItems="center" justifyContent="space-between" spacing={2} className="flex-wrap">
              <Stack direction="row" spacing={1.5} alignItems="center">
                <IconButton sx={{ bgcolor: 'rgba(91,140,255,0.15)', border: '1px solid rgba(91,140,255,0.35)' }}>
                  <MenuRoundedIcon />
                </IconButton>
                <Box>
                  <Typography variant="h5" fontWeight={700}>
                    Kill Tony Console
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Transcript scraping dashboard
                  </Typography>
                </Box>
              </Stack>

              <Stack direction="row" spacing={1.2} alignItems="center">
                <Chip icon={<DarkModeRoundedIcon />} label="Dark" color="primary" variant="outlined" />
                <Avatar sx={{ bgcolor: 'primary.main', width: 34, height: 34 }}>KT</Avatar>
              </Stack>
            </Stack>
          </CardContent>
        </Card>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[260px_1fr]">
          <Card sx={{ background: '#141f36', border: '1px solid #1f2a44' }}>
            <CardContent>
              <Typography variant="overline" color="text.secondary">
                SCRAPE OPTIONS
              </Typography>
              <Stack spacing={2} className="mt-2">
                <TextField
                  type="number"
                  label="Episode limit"
                  value={limit}
                  onChange={(event) => setLimit(Math.max(1, Number(event.target.value) || 1))}
                  inputProps={{ min: 1, max: 5000 }}
                  size="small"
                />
                <TextField
                  label="Language"
                  value={lang}
                  onChange={(event) => setLang(event.target.value)}
                  size="small"
                />
                <TextField
                  label="SQLite path"
                  value={sqlitePath}
                  onChange={(event) => setSqlitePath(event.target.value)}
                  size="small"
                />

                <Button variant="contained" startIcon={<PlayCircleRoundedIcon />} disabled={running} onClick={startScrape}>
                  Start scraping
                </Button>
                <Button
                  variant="outlined"
                  onClick={() => {
                    setStagedRows([]);
                    setLastCommitCount(null);
                  }}
                >
                  Clear staged data
                </Button>
              </Stack>
            </CardContent>
          </Card>

          <div className="space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <Card sx={{ background: 'linear-gradient(135deg, #1f3474, #223d88)', border: '1px solid #3252a6' }}>
                <CardContent>
                  <Typography color="rgba(255,255,255,0.8)">Episodes Processed</Typography>
                  <Typography variant="h4" fontWeight={700}>{progress.done}</Typography>
                </CardContent>
              </Card>
              <Card sx={{ background: 'linear-gradient(135deg, #12466b, #145a88)', border: '1px solid #1e71a8' }}>
                <CardContent>
                  <Typography color="rgba(255,255,255,0.8)">Staged Rows</Typography>
                  <Typography variant="h4" fontWeight={700}>{stagedRows.length}</Typography>
                </CardContent>
              </Card>
              <Card sx={{ background: 'linear-gradient(135deg, #4f2f57, #663b6f)', border: '1px solid #855292' }}>
                <CardContent>
                  <Typography color="rgba(255,255,255,0.8)">Datastore Rows</Typography>
                  <Typography variant="h4" fontWeight={700}>{tableRows.length}</Typography>
                </CardContent>
              </Card>
            </div>

            <Card sx={{ background: '#141f36', border: '1px solid #1f2a44' }}>
              <CardContent>
                <Stack direction="row" justifyContent="space-between" alignItems="center" className="mb-2 flex-wrap gap-2">
                  <Typography variant="h6">Scrape Status</Typography>
                  <Chip label={running ? 'Running' : 'Idle'} color={running ? 'secondary' : 'default'} />
                </Stack>
                <LinearProgress variant="determinate" value={progressPercent} />
                <Typography variant="body2" color="text.secondary" className="mt-2">
                  Processed {progress.done} / {progress.total} episodes
                </Typography>

                <Stack direction="row" spacing={1} className="mt-3 flex-wrap">
                  <Button variant="contained" disabled={stagedRows.length === 0} onClick={commitRows}>
                    Commit staged rows
                  </Button>
                  <Button variant="outlined" startIcon={<StorageRoundedIcon />} onClick={refreshDatastore}>
                    Refresh datastore
                  </Button>
                </Stack>

                <Box className="mt-3 space-y-2">
                  {running && <Alert severity="info">Scrape is running. Polling status every second.</Alert>}
                  {!running && Boolean(lastError) && <Alert severity="error">{lastError}</Alert>}
                  {!running && stagedRows.length > 0 && (
                    <Alert severity="success">Scrape complete: {stagedRows.length} staged transcript rows</Alert>
                  )}
                  {lastCommitCount !== null && (
                    <Alert severity="success">Committed {lastCommitCount} rows to {sqlitePath}.</Alert>
                  )}
                </Box>
              </CardContent>
            </Card>
          </div>
        </div>

        <Card sx={{ background: '#141f36', border: '1px solid #1f2a44' }}>
          <CardContent>
            <Typography variant="h6" className="mb-2">
              Real-time Logs
            </Typography>
            <Paper
              variant="outlined"
              className="max-h-64 overflow-auto bg-slate-950 p-3 font-mono text-xs text-slate-100"
              sx={{ borderColor: '#334155' }}
            >
              {(logs.length ? logs : ['(no logs yet)']).join('\n')}
            </Paper>
          </CardContent>
        </Card>

        <Card sx={{ background: '#141f36', border: '1px solid #1f2a44' }}>
          <CardContent>
            <Stack direction="row" justifyContent="space-between" alignItems="center" className="mb-2 flex-wrap gap-2">
              <Typography variant="h6">Staged data</Typography>
              <Chip color="primary" label={`${filteredStagedRows.length} rows`} />
            </Stack>

            <Stack direction="row" spacing={1.5} className="mb-4 flex-wrap">
              <TextField
                fullWidth
                label="Filter by episode title"
                value={episodeFilter}
                onChange={(event) => setEpisodeFilter(event.target.value)}
                size="small"
              />
              <Button
                component="a"
                href={stagedCsvHref}
                download="staged_transcripts.csv"
                variant="outlined"
                startIcon={<DownloadRoundedIcon />}
                disabled={filteredStagedRows.length === 0}
              >
                CSV
              </Button>
            </Stack>

            <Divider className="mb-3" />

            <TableContainer component={Paper} variant="outlined" className="max-h-96" sx={{ borderColor: '#2b3a58', background: '#0f172a' }}>
              <Table stickyHeader size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Episode #</TableCell>
                    <TableCell>Episode title</TableCell>
                    <TableCell>Video ID</TableCell>
                    <TableCell>Minute</TableCell>
                    <TableCell>Text</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {filteredStagedRows.map((row, index) => (
                    <TableRow key={`${row.youtube_video_id}-${row.minute_index}-${index}`}>
                      <TableCell>{row.episode_number ?? '-'}</TableCell>
                      <TableCell>{row.episode_title ?? '-'}</TableCell>
                      <TableCell>{row.youtube_video_id ?? '-'}</TableCell>
                      <TableCell>{row.minute_index}</TableCell>
                      <TableCell className="max-w-[40rem] truncate">{row.text}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </CardContent>
        </Card>

        <Card sx={{ background: '#141f36', border: '1px solid #1f2a44' }}>
          <CardContent>
            <Stack direction="row" justifyContent="space-between" alignItems="center" className="mb-3 flex-wrap gap-2">
              <Typography variant="h6">Datastore view</Typography>
              <Stack direction="row" spacing={1.5} className="flex-wrap">
                <TextField
                  type="number"
                  label="Rows"
                  value={rowLimit}
                  onChange={(event) => setRowLimit(Math.max(10, Number(event.target.value) || 10))}
                  inputProps={{ min: 10, max: 5000 }}
                  size="small"
                />
                <Button variant="outlined" startIcon={<SearchRoundedIcon />} onClick={refreshDatastore}>
                  Query
                </Button>
              </Stack>
            </Stack>

            <TableContainer component={Paper} variant="outlined" className="max-h-96" sx={{ borderColor: '#2b3a58', background: '#0f172a' }}>
              <Table stickyHeader size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Transcript row ID</TableCell>
                    <TableCell>Episode #</TableCell>
                    <TableCell>Episode title</TableCell>
                    <TableCell>Minute index</TableCell>
                    <TableCell>Text</TableCell>
                    <TableCell>Scraped at</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {tableRows.map((row, idx) => (
                    <TableRow key={`${row.transcript_row_id ?? idx}-${idx}`}>
                      <TableCell>{row.transcript_row_id ?? '-'}</TableCell>
                      <TableCell>{row.episode_number ?? '-'}</TableCell>
                      <TableCell>{row.episode_title ?? '-'}</TableCell>
                      <TableCell>{row.minute_index}</TableCell>
                      <TableCell className="max-w-[40rem] truncate">{row.text}</TableCell>
                      <TableCell>{row.scraped_at ?? '-'}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </CardContent>
        </Card>
      </Container>
    </ThemeProvider>
  );
}
