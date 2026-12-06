import { RiskLevel } from '../types';

export interface SampleRepoItem {
  name: string;
  url: string;
  description: string;
  lastMeasuredScore: number;
  lastMeasuredLevel: RiskLevel;
}

export interface SampleRepoGroup {
  id: 'low-risk' | 'high-risk';
  title: string;
  subtitle: string;
  items: SampleRepoItem[];
}

export const SAMPLE_REPO_GROUPS: SampleRepoGroup[] = [
  {
    id: 'low-risk',
    title: 'Low-Risk Examples',
    subtitle: 'Curated public repositories with clean structure and strong automated test suites.',
    items: [
      {
        name: 'tiangolo/typer',
        url: 'https://github.com/tiangolo/typer',
        description: 'Modern Python CLI framework built on type hints with modular code and tests.',
        lastMeasuredScore: 20,
        lastMeasuredLevel: 'LOW',
      },
      {
        name: 'tiangolo/sqlmodel',
        url: 'https://github.com/tiangolo/sqlmodel',
        description: 'SQL databases in Python combining SQLAlchemy and Pydantic with focused modules.',
        lastMeasuredScore: 20,
        lastMeasuredLevel: 'LOW',
      },
    ],
  },
  {
    id: 'high-risk',
    title: 'High-Risk Examples',
    subtitle: 'Curated public repositories with higher complexity, churn hotspots, or test gaps.',
    items: [
      {
        name: 's0md3v/XSStrike',
        url: 'https://github.com/s0md3v/XSStrike',
        description: 'Security testing suite with dense parsing logic and limited automated test coverage.',
        lastMeasuredScore: 69,
        lastMeasuredLevel: 'HIGH',
      },
      {
        name: 'soimort/you-get',
        url: 'https://github.com/soimort/you-get',
        description: 'Multi-extractor CLI downloader with large module surface and high historical churn.',
        lastMeasuredScore: 54,
        lastMeasuredLevel: 'HIGH',
      },
    ],
  },
];
