"""Stands in for a build step that needs a token, such as a download from a private
package index. It checks that the token arrived, and never prints it."""
import os
import sys

token = os.environ.get("BUILD_TOKEN", "")
if not token:
    sys.exit("no build token: pass one with --secret id=build_token,src=<file>")
print(f"build token received, {len(token)} characters")
