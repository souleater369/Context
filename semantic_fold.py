import os
import importlib
import tiktoken
from pathlib import Path
from tree_sitter import Language, Parser

# ==========================================
# 1. THE COMPRESSION ENGINE (Phase 1)
# ==========================================
class UniversalSemanticFold:
    def __init__(self):
        # The Master Registry
        # Maps file extensions to their Tree-sitter package and specific "fluff" node names.
        self.registry = {
            # --- WEB & SCRIPTING ---
            ".py":    {"pkg": "tree_sitter_python",     "fluff": ["comment", "string"]},
            ".js":    {"pkg": "tree_sitter_javascript", "fluff": ["comment", "string"]},
            ".jsx":   {"pkg": "tree_sitter_javascript", "fluff": ["comment", "string"]},
            ".ts":    {"pkg": "tree_sitter_typescript", "fluff": ["comment", "string"]},
            ".tsx":   {"pkg": "tree_sitter_typescript", "fluff": ["comment", "string"]},
            ".rb":    {"pkg": "tree_sitter_ruby",       "fluff": ["comment", "string"]},
            ".php":   {"pkg": "tree_sitter_php",        "fluff": ["comment", "string"]},
            ".lua":   {"pkg": "tree_sitter_lua",        "fluff": ["comment", "string"]},
            ".sh":    {"pkg": "tree_sitter_bash",       "fluff": ["comment", "string"]},
            ".bash":  {"pkg": "tree_sitter_bash",       "fluff": ["comment", "string"]},
            
            # --- SYSTEMS & COMPILED ---
            ".c":     {"pkg": "tree_sitter_c",          "fluff": ["comment", "string_literal"]},
            ".cpp":   {"pkg": "tree_sitter_cpp",        "fluff": ["comment", "string_literal", "raw_string_literal"]},
            ".cc":    {"pkg": "tree_sitter_cpp",        "fluff": ["comment", "string_literal", "raw_string_literal"]},
            ".h":     {"pkg": "tree_sitter_cpp",        "fluff": ["comment", "string_literal", "raw_string_literal"]},
            ".hpp":   {"pkg": "tree_sitter_cpp",        "fluff": ["comment", "string_literal", "raw_string_literal"]},
            ".rs":    {"pkg": "tree_sitter_rust",       "fluff": ["line_comment", "block_comment", "string_literal", "raw_string_literal"]},
            ".go":    {"pkg": "tree_sitter_go",         "fluff": ["comment", "interpreted_string_literal", "raw_string_literal"]},
            ".zig":   {"pkg": "tree_sitter_zig",        "fluff": ["line_comment", "string_literal"]},
            
            # --- ENTERPRISE & MOBILE ---
            ".java":  {"pkg": "tree_sitter_java",       "fluff": ["line_comment", "block_comment", "string_literal"]},
            ".cs":    {"pkg": "tree_sitter_c_sharp",    "fluff": ["comment", "string_literal", "interpolated_string_expression"]},
            ".kt":    {"pkg": "tree_sitter_kotlin",     "fluff": ["line_comment", "multiline_comment", "string_literal"]},
            ".swift": {"pkg": "tree_sitter_swift",      "fluff": ["line_comment", "multiline_comment", "string_literal"]},
            ".dart":  {"pkg": "tree_sitter_dart",       "fluff": ["comment", "string_literal"]},
            ".m":     {"pkg": "tree_sitter_objc",       "fluff": ["comment", "string_literal"]},
            
            # --- FUNCTIONAL & DATA ---
            ".scala": {"pkg": "tree_sitter_scala",      "fluff": ["comment", "string"]},
            ".ex":    {"pkg": "tree_sitter_elixir",     "fluff": ["comment", "string"]},
            ".exs":   {"pkg": "tree_sitter_elixir",     "fluff": ["comment", "string"]},
            ".erl":   {"pkg": "tree_sitter_erlang",     "fluff": ["comment", "string"]},
            ".r":     {"pkg": "tree_sitter_r",          "fluff": ["comment", "string"]},
            
            # --- MARKUP & STYLES (Optional, but useful for full repo mapping) ---
            ".html":  {"pkg": "tree_sitter_html",       "fluff": ["comment"]},
            ".css":   {"pkg": "tree_sitter_css",        "fluff": ["comment"]},
            ".json":  {"pkg": "tree_sitter_json",       "fluff": ["comment"]} # Only if parsing jsonc/json with comments
        }
        self.loaded_languages = {}

    def _load_language(self, ext):
        """Dynamically imports the grammar only when needed."""
        if ext in self.loaded_languages:
            return self.loaded_languages[ext]
            
        lang_config = self.registry.get(ext)
        if not lang_config:
            return None
            
        try:
            module = importlib.import_module(lang_config["pkg"])
            lang = Language(module.language())
            self.loaded_languages[ext] = lang
            return lang
        except ImportError:
            # We print a visible warning so you know exactly why a file was skipped
            print(f"[Warning] Package '{lang_config['pkg']}' not installed. Skipping {ext} files.")
            # Set to False so we don't keep printing the warning for every single file
            self.registry[ext]["pkg"] = None 
            return None

    def compress_file(self, filename, source_code):
        ext = Path(filename).suffix
        lang = self._load_language(ext)
        
        # If language isn't supported or installed, return original code safely
        if not lang:
            return source_code
            
        parser = Parser()
        parser.set_language(lang)
        
        source_bytes = source_code.encode('utf-8', errors='ignore')
        tree = parser.parse(source_bytes)
        clean_code_bytes = bytearray(source_bytes)
        
        nodes_to_delete = []
        fluff_types = self.registry[ext]["fluff"]
        
        # The Universal Cursor
        def walk_tree(node):
            if node.type in fluff_types:
                nodes_to_delete.append((node.start_byte, node.end_byte))
            for child in node.children:
                walk_tree(child)

        walk_tree(tree.root_node)

        # Sort nodes by start_byte, then reverse to delete from bottom to top
        # This prevents byte indices from shifting while we delete!
        nodes_to_delete.sort(key=lambda x: x[0])
        for start, end in reversed(nodes_to_delete):
            del clean_code_bytes[start:end]

        return clean_code_bytes.decode('utf-8', errors='ignore').strip()

# ==========================================
# 2. THE METROLOGY BENCHMARKER 
# ==========================================
class ResearchBenchmarker:
    """Calculates strict T_raw, T_comp, and Reduction Rate."""
    def __init__(self, compressor_engine):
        self.engine = compressor_engine
        self.tokenizer = tiktoken.get_encoding("cl100k_base")

    def run_benchmark(self, filename, raw_code):
        raw_tokens = len(self.tokenizer.encode(raw_code))
        compressed_code = self.engine.compress_file(filename, raw_code)
        comp_tokens = len(self.tokenizer.encode(compressed_code))
        
        reduction_rate = 0.0
        if raw_tokens > 0:
            reduction_rate = ((raw_tokens - comp_tokens) / raw_tokens) * 100
            
        return {
            "File": filename,
            "T_raw": raw_tokens,
            "T_comp": comp_tokens,
            "Reduction": reduction_rate,
            "Output": compressed_code
        }

# ==========================================
# 3. THE REPOSITORY CRAWLER
# ==========================================
def benchmark_github_repo(repo_path, benchmarker, engine):
    total_raw = 0
    total_comp = 0
    processed_files = 0
    
    ignore_dirs = {'.git', 'node_modules', 'venv', '__pycache__', 'dist', 'build'}
    
    print(f"\nScanning repository: {repo_path}...")
    print(f"{'Filename':<40} | {'T_raw':<8} | {'T_comp':<8} | {'Reduction'}")
    print("-" * 75)
    
    if not os.path.exists(repo_path):
        print(f"Error: Directory '{repo_path}' does not exist.")
        return

    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        
        for file in files:
            ext = Path(file).suffix
            if ext in engine.registry:
                filepath = os.path.join(root, file)
                
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        code = f.read()
                        
                    results = benchmarker.run_benchmark(file, code)
                    
                    total_raw += results['T_raw']
                    total_comp += results['T_comp']
                    processed_files += 1
                    
                    # Truncate filename if it's too long for the table
                    display_name = file if len(file) <= 39 else file[:36] + "..."
                    print(f"{display_name:<40} | {results['T_raw']:<8} | {results['T_comp']:<8} | {results['Reduction']:.2f}%")
                    
                except Exception as e:
                    pass # Skip unreadable files

    if total_raw > 0:
        total_reduction = ((total_raw - total_comp) / total_raw) * 100
        print("=" * 75)
        print("=== REPOSITORY AGGREGATE RESULTS ===")
        print(f"Total Files Processed:     {processed_files}")
        print(f"Total Original Tokens:     {total_raw:,}")
        print(f"Total Compressed Tokens:   {total_comp:,}")
        print(f"Net Context Saved:         {total_raw - total_comp:,} tokens")
        print(f"Aggregate Reduction Rate:  {total_reduction:.2f}%")
    else:
        print("\nNo valid supported files found in the repository.")

# ==========================================
# 4. EXECUTION ENTRY POINT
# ==========================================
if __name__ == "__main__":
    compressor = UniversalSemanticFold()
    benchmarker = ResearchBenchmarker(compressor)
    
    # ---------------------------------------------------------
    # INSTRUCTION:
    # Change this path to point to a real project folder on your PC
    # e.g., target_repository = "C:/Users/Arna/Projects/Codemap"
    # ---------------------------------------------------------
    target_repository = "./linguist" 
    
    benchmark_github_repo(target_repository, benchmarker, compressor)