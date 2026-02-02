"""
NOX ENGINE - Neofetch-style Banner Display
Created by Lucario (Rubesh)

Displays system information in a cool terminal banner format.
"""

import platform
import sys
from datetime import datetime

VERSION = "3.1.7"
AUTHOR = "Lucario (Rubesh)"
EMAIL = "rubesh0903@gmail.com"
GITHUB = "github.com/rubesh0903"

# ANSI color codes
CYAN = "\033[96m"
MAGENTA = "\033[95m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
WHITE = "\033[97m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

NOX_LOGO = f"""
{CYAN}                                                                    
    ███╗   ██╗ ██████╗ ██╗  ██╗    ███████╗███╗   ██╗ ██████╗ ██╗███╗   ██╗███████╗
    ████╗  ██║██╔═══██╗╚██╗██╔╝    ██╔════╝████╗  ██║██╔════╝ ██║████╗  ██║██╔════╝
    ██╔██╗ ██║██║   ██║ ╚███╔╝     █████╗  ██╔██╗ ██║██║  ███╗██║██╔██╗ ██║█████╗  
    ██║╚██╗██║██║   ██║ ██╔██╗     ██╔══╝  ██║╚██╗██║██║   ██║██║██║╚██╗██║██╔══╝  
    ██║ ╚████║╚██████╔╝██╔╝ ██╗    ███████╗██║ ╚████║╚██████╔╝██║██║ ╚████║███████╗
    ╚═╝  ╚═══╝ ╚═════╝ ╚═╝  ╚═╝    ╚══════╝╚═╝  ╚═══╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝╚══════╝
{RESET}"""

NOX_LOGO_SMALL = f"""
{CYAN}    ╔╗╔╔═╗═╗ ╦  ╔═╗╔╗╔╔═╗╦╔╗╔╔═╗
    ║║║║ ║╔╩╦╝  ║╣ ║║║║ ╦║║║║║╣ 
    ╝╚╝╚═╝╩ ╚═  ╚═╝╝╚╝╚═╝╩╝╚╝╚═╝{RESET}"""


def get_system_info():
    """Gather system information for display."""
    return {
        "OS": f"{platform.system()} {platform.release()}",
        "Python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "Architecture": platform.machine(),
        "Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def print_banner(compact: bool = False):
    """
    Print the NOX ENGINE neofetch-style banner.
    
    Args:
        compact: If True, use smaller logo
    """
    logo = NOX_LOGO_SMALL if compact else NOX_LOGO
    sys_info = get_system_info()
    
    print(logo)
    print(f"{MAGENTA}    ═══════════════════════════════════════════════════════════════════════════{RESET}")
    print()
    print(f"    {YELLOW}▓▓{RESET} {BOLD}Neural Observation & Execution{RESET}")
    print(f"    {DIM}\"Time reveals. Liquidity confirms. Execution follows.\"{RESET}")
    print()
    print(f"    {WHITE}┌──────────────────────────────────────────────────────────────────┐{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}Version{RESET}      {GREEN}v{VERSION}{RESET}                                           {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}Author{RESET}       {GREEN}{AUTHOR}{RESET}                                    {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}Email{RESET}        {GREEN}{EMAIL}{RESET}                               {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}License{RESET}      {GREEN}MIT{RESET}                                               {WHITE}│{RESET}")
    print(f"    {WHITE}├──────────────────────────────────────────────────────────────────┤{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}OS{RESET}           {WHITE}{sys_info['OS']:<40}{RESET}         {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}Python{RESET}       {WHITE}{sys_info['Python']:<40}{RESET}         {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}Arch{RESET}         {WHITE}{sys_info['Architecture']:<40}{RESET}         {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {CYAN}Time{RESET}         {WHITE}{sys_info['Time']:<40}{RESET}         {WHITE}│{RESET}")
    print(f"    {WHITE}├──────────────────────────────────────────────────────────────────┤{RESET}")
    print(f"    {WHITE}│{RESET}  {YELLOW}Models{RESET}       {WHITE}2024_MENTORSHIP | SILVER_BULLET{RESET}                   {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {YELLOW}Framework{RESET}    {WHITE}ICT (Inner Circle Trader){RESET}                        {WHITE}│{RESET}")
    print(f"    {WHITE}│{RESET}  {YELLOW}Strategy{RESET}     {WHITE}Time → Liquidity → Structure → Execute{RESET}           {WHITE}│{RESET}")
    print(f"    {WHITE}└──────────────────────────────────────────────────────────────────┘{RESET}")
    print()


def print_banner_minimal():
    """Print a minimal one-line banner."""
    print(f"\n{CYAN}🌑 NOX ENGINE{RESET} {GREEN}v{VERSION}{RESET} | {DIM}by {AUTHOR} <{EMAIL}>{RESET}\n")


def print_startup_banner():
    """Print the full startup banner with strategy info."""
    print_banner(compact=False)
    print(f"    {GREEN}✓{RESET} Strategy Guard Active")
    print(f"    {GREEN}✓{RESET} 14 Locked Files Protected")
    print(f"    {GREEN}✓{RESET} Ready for Execution")
    print()
    print(f"    {MAGENTA}═══════════════════════════════════════════════════════════════════════════{RESET}")
    print()


if __name__ == "__main__":
    # Demo all banner styles
    print("\n" + "="*80)
    print("FULL BANNER:")
    print("="*80)
    print_banner(compact=False)
    
    print("\n" + "="*80)
    print("COMPACT BANNER:")
    print("="*80)
    print_banner(compact=True)
    
    print("\n" + "="*80)
    print("MINIMAL BANNER:")
    print("="*80)
    print_banner_minimal()
    
    print("\n" + "="*80)
    print("STARTUP BANNER:")
    print("="*80)
    print_startup_banner()
