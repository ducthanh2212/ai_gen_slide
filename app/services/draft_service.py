"""
Draft service for managing user drafts in MySQL database.
"""
import os
import logging
from typing import Optional, Dict
from datetime import datetime
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from fastapi import HTTPException

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'auto_slide_db'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'charset': 'utf8mb4',
    'collation': 'utf8mb4_unicode_ci'
}


def get_db_connection():
    """
    Create and return a database connection.
    
    Returns:
        mysql.connector.connection: Database connection object
    """
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        if connection.is_connected():
            logger.info("Successfully connected to MySQL database")
            return connection
    except Error as e:
        logger.error(f"Error connecting to MySQL database: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Database connection failed: {str(e)}"
        )


def init_db():
    """
    Initialize database and create tables if they don't exist.
    """
    connection = None
    cursor = None
    
    try:
        # First, connect without specifying database to create it if needed
        temp_config = DB_CONFIG.copy()
        database_name = temp_config.pop('database')
        
        connection = mysql.connector.connect(**temp_config)
        cursor = connection.cursor()
        
        # Create database if it doesn't exist
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        logger.info(f"Database '{database_name}' created or already exists")
        
        # Close temporary connection
        cursor.close()
        connection.close()
        
        # Now connect to the specific database
        connection = get_db_connection()
        cursor = connection.cursor()
        
        # Create drafts table
        create_table_query = """
        CREATE TABLE IF NOT EXISTS drafts (
            email VARCHAR(255) PRIMARY KEY NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """
        
        cursor.execute(create_table_query)
        connection.commit()
        logger.info("Drafts table created or already exists")
        
    except Error as e:
        logger.error(f"Error initializing database: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Database initialization failed: {str(e)}"
        )
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def save_draft(email: str, content: str) -> bool:
    """
    Save or update a draft for the given email.
    
    Args:
        email: User's email address
        content: Draft content to save
        
    Returns:
        bool: True if successful
        
    Raises:
        HTTPException: If database operation fails
    """
    connection = None
    cursor = None
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        # Use INSERT ... ON DUPLICATE KEY UPDATE for upsert operation
        query = """
        INSERT INTO drafts (email, content) 
        VALUES (%s, %s) 
        ON DUPLICATE KEY UPDATE 
        content = VALUES(content), 
        updated_at = CURRENT_TIMESTAMP
        """
        
        cursor.execute(query, (email, content))
        connection.commit()
        
        if cursor.rowcount > 0:
            logger.info(f"Draft saved successfully for email: {email}")
            return True
        else:
            logger.warning(f"No rows affected when saving draft for email: {email}")
            return False
            
    except Error as e:
        logger.error(f"Error saving draft for email {email}: {e}")
        if connection:
            connection.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save draft: {str(e)}"
        )
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def get_draft(email: str) -> Optional[Dict[str, str]]:
    """
    Retrieve a draft for the given email.
    
    Args:
        email: User's email address
        
    Returns:
        Dict with draft data or None if not found
        
    Raises:
        HTTPException: If database operation fails
    """
    connection = None
    cursor = None
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = """
        SELECT email, content, created_at, updated_at 
        FROM drafts 
        WHERE email = %s
        """
        
        cursor.execute(query, (email,))
        result = cursor.fetchone()
        
        if result:
            # Format timestamps to ISO format
            result['created_at'] = result['created_at'].strftime('%Y-%m-%dT%H:%M:%SZ') if result['created_at'] else ""
            result['updated_at'] = result['updated_at'].strftime('%Y-%m-%dT%H:%M:%SZ') if result['updated_at'] else ""
            
            logger.info(f"Draft retrieved successfully for email: {email}")
            return result
        else:
            logger.info(f"No draft found for email: {email}")
            return None
            
    except Error as e:
        logger.error(f"Error retrieving draft for email {email}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve draft: {str(e)}"
        )
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def delete_draft(email: str) -> bool:
    """
    Delete a draft for the given email.
    
    Args:
        email: User's email address
        
    Returns:
        bool: True if draft was deleted, False if not found
        
    Raises:
        HTTPException: If database operation fails
    """
    connection = None
    cursor = None
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        query = "DELETE FROM drafts WHERE email = %s"
        cursor.execute(query, (email,))
        connection.commit()
        
        if cursor.rowcount > 0:
            logger.info(f"Draft deleted successfully for email: {email}")
            return True
        else:
            logger.info(f"No draft found to delete for email: {email}")
            return False
            
    except Error as e:
        logger.error(f"Error deleting draft for email {email}: {e}")
        if connection:
            connection.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete draft: {str(e)}"
        )
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def get_all_drafts() -> list:
    """
    Get all drafts from database (for admin/debug purposes).
    
    Returns:
        List of all drafts
        
    Raises:
        HTTPException: If database operation fails
    """
    connection = None
    cursor = None
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = """
        SELECT email, 
               LEFT(content, 100) as content_preview,
               created_at, 
               updated_at 
        FROM drafts 
        ORDER BY updated_at DESC
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        # Format timestamps
        for result in results:
            result['created_at'] = result['created_at'].strftime('%Y-%m-%dT%H:%M:%SZ') if result['created_at'] else ""
            result['updated_at'] = result['updated_at'].strftime('%Y-%m-%dT%H:%M:%SZ') if result['updated_at'] else ""
        
        logger.info(f"Retrieved {len(results)} drafts from database")
        return results
        
    except Error as e:
        logger.error(f"Error retrieving all drafts: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve drafts: {str(e)}"
        )
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()
