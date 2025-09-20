def create_fallback_outline_new(prompt: str, num_slides: int, theme: str) -> Dict[str, Any]:
    """Create a comprehensive fallback outline using template manager."""
    logger.warning(f"🔄 Using template-based fallback generation for prompt: '{prompt[:50]}...'")
    logger.info("📝 This means Gemini API failed - check logs above for details")
    
    # Use template manager to get appropriate fallback
    outline = template_manager.get_fallback_template(prompt, num_slides, theme)
    
    logger.info(f"✅ Generated fallback outline with {len(outline.get('slides', []))} slides using template system")
    return outline
