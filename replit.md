# Quantro Backend Server

## Overview

Quantro is a Flask-based web application that appears to be an AI assistant platform ("Your AI Co-founder"). The current implementation focuses on an admin panel that allows administrators to customize the application's appearance and behavior through a settings management system.

The application uses a simple JSON file-based persistence layer for storing configuration settings, with a focus on theming and UI customization capabilities.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Framework
- **Technology**: Flask (Python)
- **Rationale**: Lightweight Python web framework suitable for rapid development and simple deployments
- **Pattern**: Server-side rendering with Jinja2 templates

### Configuration Management
- **Storage**: JSON file (`quantro_settings.json`)
- **Approach**: Global settings dictionary loaded at startup and persisted on changes
- **Configurable Options**:
  - Primary theme color
  - Chat background image
  - Ads enabled/disabled toggle
  - Notification text
- **Trade-off**: Simple file-based storage chosen over database for configuration simplicity; may need migration to proper database for multi-instance deployments

### Frontend Architecture
- **Rendering**: Server-side templates (Jinja2)
- **Styling**: CSS with CSS custom properties (variables) for dynamic theming
- **Design System**: 
  - Poppins font family
  - Curved borders (18px radius) - "No Sharp Edge" design philosophy
  - Gradient headers with primary color integration
- **Dynamic Theming**: Flask passes settings to templates, which inject values into CSS variables

### Route Structure
- `/admin` - Admin panel for system configuration (GET/POST)

## External Dependencies

### Third-Party Services
- **Google Fonts**: Poppins font loaded via CDN (`fonts.googleapis.com`)

### Python Dependencies
- **Flask**: Web framework
- **Standard Library**: `os`, `json` for file operations and configuration

### Environment Variables
- `SECRET_KEY`: Flask session secret (defaults to hardcoded fallback - should be properly set in production)

### Data Storage
- **Current**: Local JSON file storage
- **Note**: No database currently configured; suitable for adding PostgreSQL or other database if scaling is needed