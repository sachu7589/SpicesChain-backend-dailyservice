#!/usr/bin/env python3
"""
Application entry point
"""
import os
from app import app
from config import config

if __name__ == '__main__':
    # Get configuration based on environment
    config_name = os.environ.get('FLASK_ENV', 'default')
    app.config.from_object(config[config_name])
    
    # Run the application
    app.run(
        host='0.0.0.0',
        port=app.config['PORT'],
        debug=app.config['DEBUG']
    )
