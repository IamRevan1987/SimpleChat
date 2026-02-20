class Guardrails:
    def __init__(self, config_manager):
        self.config = config_manager

    def sanitize_input(self, text):
        """
        Clean user input before sending to LLM.
        """
        if not text:
            return ""
        return text.strip()

    def validate_output(self, text):
        """
        Check LLM output for safety/policy violations.
        """
        # Placeholder for more complex logic
        # For now, just basic strip and check empty
        if not text:
            return ""
        
        # specific hard-stop on fabrication signals?
        # e.g. "I cannot answer..." or similar
        
        return text.strip()

