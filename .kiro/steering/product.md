# Product Overview

This is an AI-powered job application automation system that intelligently applies to jobs by reading URLs from Google Sheets, analyzing application forms with AI, and automatically filling and submitting applications while tracking results.

## Core Functionality

- **Automated Job Applications**: End-to-end automation from URL reading to application submission
- **AI Form Analysis**: Uses Google Gemini AI to understand and fill complex job application forms
- **Google Sheets Integration**: Reads job URLs and writes application results to Google Sheets
- **Smart Form Handling**: Handles various form elements including radio buttons, dropdowns, file uploads, and CAPTCHAs
- **Anti-Detection**: Human-like behavior simulation with randomized delays and user agent rotation
- **Comprehensive Tracking**: Detailed logging and result tracking with success/failure analysis

## Key Components

- **Main Controller**: Orchestrates the entire automation workflow
- **Browser Engine**: Handles web automation using browser-use library with Playwright
- **AI Analyzer**: Analyzes forms and generates responses using Google Gemini
- **Sheets Manager**: Manages Google Sheets integration for data I/O
- **Resume Manager**: Handles resume data and field mapping
- **Application Tracker**: Tracks application results and generates reports

## Target Users

Job seekers who want to automate the repetitive process of filling out job application forms while maintaining quality and personalization through AI assistance.