"""
Template manager for handling multiple sample outlines
"""
import json
import random
import os
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class TemplateManager:
    """Manages multiple presentation templates for AI reference and fallback"""
    
    def __init__(self, samples_dir: str = "samples"):
        self.samples_dir = samples_dir
        self.templates = {}
        self.template_files = []
        self._load_all_templates()
    
    def _load_all_templates(self):
        """Load all JSON template files from samples directory"""
        try:
            if not os.path.exists(self.samples_dir):
                logger.warning(f"Samples directory not found: {self.samples_dir}")
                return
            
            # Get all JSON files in samples directory
            json_files = [f for f in os.listdir(self.samples_dir) if f.endswith('.json')]
            
            for filename in json_files:
                filepath = os.path.join(self.samples_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        template_data = json.load(f)
                        
                    # Validate template structure
                    if self._validate_template(template_data):
                        template_name = filename.replace('.json', '')
                        self.templates[template_name] = template_data
                        self.template_files.append(filename)
                        logger.info(f"✅ Loaded template: {filename}")
                    else:
                        logger.warning(f"⚠️ Invalid template structure: {filename}")
                        
                except Exception as e:
                    logger.error(f"❌ Error loading {filename}: {str(e)}")
            
            logger.info(f"📁 Successfully loaded {len(self.templates)} templates from {self.samples_dir}")
            
        except Exception as e:
            logger.error(f"❌ Error accessing samples directory: {str(e)}")
    
    def _validate_template(self, template: Dict[str, Any]) -> bool:
        """Validate template structure"""
        required_fields = ['title', 'theme', 'slides']
        
        # Check required top-level fields
        for field in required_fields:
            if field not in template:
                return False
        
        # Check slides structure
        slides = template.get('slides', [])
        if not isinstance(slides, list) or len(slides) == 0:
            return False
        
        # Check each slide has required fields
        for slide in slides:
            if not isinstance(slide, dict):
                return False
            if 'title' not in slide or 'layout' not in slide:
                return False
        
        return True
    
    def get_random_template(self) -> Dict[str, Any]:
        """Get a random template for AI reference"""
        if not self.templates:
            logger.warning("No templates available, using default")
            return self._get_default_template()
        
        template_name = random.choice(list(self.templates.keys()))
        template = self.templates[template_name].copy()
        
        # Add template name to the template for reference
        template['_template_name'] = template_name
        
        logger.info(f"🎲 Selected random template: {template_name}")
        logger.info(f"Slides was choosen: {template_name}")
        return template
    
    def get_template_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get specific template by name"""
        if name in self.templates:
            logger.info(f"📋 Retrieved template: {name}")
            return self.templates[name].copy()
        
        logger.warning(f"Template not found: {name}")
        return None
    
    def get_template_by_keywords(self, keywords: List[str]) -> Dict[str, Any]:
        """Get template based on keywords in prompt"""
        keyword_text = ' '.join(keywords).lower()
        
        # Try to match keywords with template content
        best_match = None
        best_score = 0
        
        for template_name, template in self.templates.items():
            score = self._calculate_match_score(template, keyword_text)
            if score > best_score:
                best_score = score
                best_match = template_name
        
        if best_match:
            logger.info(f"🎯 Matched template by keywords: {best_match} (score: {best_score})")
            return self.templates[best_match].copy()
        
        # If no good match, return random
        logger.info("🎲 No keyword match found, using random template")
        return self.get_random_template()
    
    def _calculate_match_score(self, template: Dict[str, Any], keyword_text: str) -> int:
        """Calculate how well a template matches given keywords"""
        score = 0
        
        # Check title
        title = template.get('title', '').lower()
        for word in keyword_text.split():
            if word in title:
                score += 3
        
        # Check slide titles and content
        for slide in template.get('slides', []):
            slide_title = slide.get('title', '').lower()
            for word in keyword_text.split():
                if word in slide_title:
                    score += 2
            
            # Check card content
            for card in slide.get('cards', []):
                card_title = card.get('title', '').lower()
                bullet_points = ' '.join(card.get('bullet_points', [])).lower()
                
                for word in keyword_text.split():
                    if word in card_title:
                        score += 2
                    if word in bullet_points:
                        score += 1
        
        return score
    
    def get_fallback_template(self, prompt: str, num_slides: int, theme: str) -> Dict[str, Any]:
        """Get template for fallback when AI fails"""
        # Try to get relevant template
        keywords = prompt.lower().split()
        template = self.get_template_by_keywords(keywords)
        
        # Customize template for the specific request
        customized = self._customize_template(template, prompt, num_slides, theme)
        
        logger.info(f"🔄 Created fallback template for: '{prompt[:50]}...'")
        return customized
    
    def _customize_template(self, template: Dict[str, Any], prompt: str, num_slides: int, theme: str) -> Dict[str, Any]:
        """Customize template for specific request"""
        customized = template.copy()
        
        # Update title and theme
        customized['title'] = f"Thuyết trình về {prompt[:50]}" + ("..." if len(prompt) > 50 else "")
        customized['theme'] = theme
        
        # Adjust number of slides
        slides = customized.get('slides', [])
        
        if len(slides) > num_slides:
            # Reduce slides
            customized['slides'] = slides[:num_slides]
        elif len(slides) < num_slides:
            # Add more slides by duplicating and modifying existing ones
            while len(customized['slides']) < num_slides:
                # Pick a random existing slide to duplicate
                base_slide = random.choice(slides).copy()
                base_slide['title'] = f"{base_slide['title']} - Mở rộng"
                customized['slides'].append(base_slide)
        
        return customized
    
    def _get_default_template(self) -> Dict[str, Any]:
        """Default template when no samples available"""
        return {
            "title": "Bài Thuyết Trình Mẫu",
            "theme": "modern-blue",
            "slides": [
                {
                    "title": "Giới Thiệu",
                    "layout": "hero",
                    "subtitle": "Tổng quan về chủ đề chính",
                    "cards": [
                        {
                            "title": "Mục Tiêu Chính",
                            "bullet_points": [
                                "Hiểu rõ vấn đề cốt lõi",
                                "Nắm bắt giải pháp hiệu quả",
                                "Áp dụng vào thực tế"
                            ],
                            "image_keywords": "presentation business meeting",
                            "icon": "🎯"
                        }
                    ]
                },
                {
                    "title": "Nội Dung Chính",
                    "layout": "grid",
                    "cards": [
                        {
                            "title": "Ưu Điểm",
                            "bullet_points": [
                                "Lợi ích rõ ràng",
                                "Dễ thực hiện",
                                "Hiệu quả cao"
                            ],
                            "image_keywords": "success benefits positive",
                            "icon": "✅"
                        },
                        {
                            "title": "Thách Thức",
                            "bullet_points": [
                                "Khó khăn cần vượt qua",
                                "Yêu cầu nỗ lực",
                                "Cần sự kiên trì"
                            ],
                            "image_keywords": "challenges obstacles difficulty",
                            "icon": "⚡"
                        }
                    ]
                },
                {
                    "title": "Kết Luận",
                    "layout": "title_only",
                    "subtitle": "Tóm tắt và hướng phát triển"
                }
            ]
        }
    
    def get_templates_info(self) -> List[Dict[str, Any]]:
        """Get summary information about all available templates."""
        info_list = []
        
        for template_name, template_data in self.templates.items():
            info = {
                "name": template_name,
                "title": template_data.get("title", "Unknown"),
                "theme": template_data.get("theme", "Unknown"),
                "slide_count": len(template_data.get("slides", [])),
                "file_path": os.path.join(self.samples_dir, f"{template_name}.json")
            }
            info_list.append(info)
        
        return info_list
    
    def get_template_stats(self) -> Dict[str, Any]:
        """Get statistics about loaded templates"""
        if not self.templates:
            return {"total": 0, "files": []}
        
        stats = {
            "total": len(self.templates),
            "files": self.template_files,
            "themes": [],
            "layouts": [],
            "avg_slides": 0
        }
        
        themes = set()
        layouts = set()
        total_slides = 0
        
        for template in self.templates.values():
            themes.add(template.get('theme', 'unknown'))
            total_slides += len(template.get('slides', []))
            
            for slide in template.get('slides', []):
                layouts.add(slide.get('layout', 'unknown'))
        
        stats['themes'] = list(themes)
        stats['layouts'] = list(layouts)
        stats['avg_slides'] = round(total_slides / len(self.templates), 1) if self.templates else 0
        
        return stats


# Global template manager instance
template_manager = TemplateManager()
