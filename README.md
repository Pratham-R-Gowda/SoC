# SOC Investigation Agent

A security operations investigation agent for threat analysis, incident response, and security monitoring.

## Overview

The SOC Investigation Agent helps security teams automate and streamline incident investigation processes, including:
- Threat intelligence lookup
- Log analysis and correlation
- Incident triage and automation
- Evidence collection and preservation

## Features

- **LLM-powered analysis** - Integrated with NVIDIA Nemotron models for natural language threat analysis
- **Modular adapter system** - Support for various security tools and data sources
- **FastAPI backend** - High-performance async API for integration with existing tools
- **Configurable modes** - mock, shadow, live_readonly, and live deployment modes

## Getting Started

### Prerequisites

- Python 3.10+
- PostgreSQL database (via Supabase)
- LLM API key (NVIDIA or compatible)

### Installation

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and configure values
4. Set up database: `npm run migrate` (backend)

### Configuration

See `.env.example` for all available configuration options including:
- LLM base URL and model selection
- Database connection string
- Security settings and shared secrets
- Mode configuration (mock/shadow/live)

## Project Structure

- `agent/` - Core agent logic and processing pipeline
- `config/` - Configuration files (YAML definitions)
- `requirements.txt` - Pinned dependencies for reproducibility
- `.env.example` - Environment configuration template

## License

MIT