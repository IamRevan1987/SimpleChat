import re

class ModelRouter:
    def __init__(self):
        self.legacy_triggers = [
            "holocron", "documents", "my notes", "search", "it notes", 
            "jedi", "python", "code", "rag", "database", "archive"
        ]
        
        self.technical_triggers = [
            "NIST SP 800-61", "NIST AI RMF", "ISO/IEC 42001", "CMMC", "DFARS", "MITRE ATT&CK", "NIST",
            "SY0-701", "CompTIA A+", "Cisco CCNA", "CompTIA",
            "TCP/UDP", "APIPA", "DHCP", "S/MIME", "IMAP", "POP3", "RCE", "SQLi", "XSS", "TCP", "UDP",
            "BM25", "HyDE", "RRF", "GraphRAG", "CRAG",
            "Coursera", "Per Scholas", "OSI Model", "DNS", "HTTP", "HTTPS", "SSH"
        ]

    def classify(self, text):
        """
        Determine if the query requires RAG (Librarian) or General Chat (Orchestrator).
        Returns: 'RAG' or 'GENERAL'
        """
        text_lower = text.lower()
        
        # 1. Check Keywords
        if any(t in text_lower for t in self.legacy_triggers):
            return "RAG"
            
        # 2. Check Technical Terms (Strictness logic)
        for trigger in self.technical_triggers:
            # If trigger is acronym-heavy (>=3 uppercase), case sensitive check
            upper_count = sum(1 for c in trigger if c.isupper())
            if upper_count >= 3:
                if trigger in text:
                    return "RAG"
            else:
                if trigger.lower() in text_lower:
                    return "RAG"
        
        # 3. Heuristics for "Questions about facts" vs "Chat"
        # (Optional: Add more logic here)
        
        return "GENERAL"
