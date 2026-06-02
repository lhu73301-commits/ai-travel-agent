"""智能出行助手 - 主程序入口"""
import sys
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from config import config
from agent import TravelAgent


console = Console()


def print_welcome():
    """打印欢迎信息"""
    welcome_text = """
[bold cyan]智能出行助手 Agent[/bold cyan]

我可以帮您：
  - 规划多种出行路线（驾车/公交/骑行/步行）
  - 查询实时天气和路况
  - 综合推荐最优方案
  - 提供出行建议

[yellow]示例：[/yellow]
  "周六下午3点从陆家嘴去迪士尼，怎么走最快？"
  "明天早上8点从北京西站去颐和园，推荐一下"
  "今天晚上从浦东机场回虹桥火车站，会堵车吗？"

[dim]输入 'exit' 或 'quit' 退出，'clear' 清除对话历史[/dim]
    """
    console.print(Panel(welcome_text, border_style="cyan"))


def main():
    """主函数"""
    # 验证配置
    try:
        config.validate()
    except ValueError as e:
        console.print(f"\n[bold red]配置错误：[/bold red]{str(e)}\n", style="red")
        console.print("请按照以下步骤配置：")
        console.print("1. 复制 .env.example 为 .env")
        console.print("2. 在 .env 文件中填入你的 API Keys")
        console.print("3. 重新运行程序\n")
        sys.exit(1)

    # 打印欢迎信息
    print_welcome()

    # 初始化 Agent
    console.print("\n[yellow]正在初始化 Agent...[/yellow]")
    try:
        agent = TravelAgent()
        console.print("[green]Agent 初始化成功！[/green]\n")
    except Exception as e:
        console.print(f"[bold red]初始化失败：[/bold red]{str(e)}\n", style="red")
        sys.exit(1)

    # 主循环
    while True:
        try:
            # 获取用户输入
            user_input = Prompt.ask("\n[bold cyan]您[/bold cyan]")

            # 处理特殊命令
            if user_input.lower() in ["exit", "quit", "退出"]:
                console.print("\n[yellow]再见！祝您出行愉快~ 👋[/yellow]\n")
                break
            elif user_input.lower() in ["clear", "清除"]:
                agent.reset_memory()
                console.print("[green]对话历史已清除[/green]")
                continue
            elif not user_input.strip():
                continue

            # 调用 Agent 处理
            console.print("\n[yellow]思考中...[/yellow]\n")
            response = agent.chat(user_input)

            # 显示回复
            console.print(Panel(
                response,
                title="[bold green]助手回复[/bold green]",
                border_style="green"
            ))

        except KeyboardInterrupt:
            console.print("\n\n[yellow]程序已中断。再见！[/yellow]\n")
            break
        except Exception as e:
            console.print(f"\n[bold red]发生错误：[/bold red]{str(e)}\n", style="red")
            console.print("[dim]请检查网络连接和 API 配置[/dim]\n")


if __name__ == "__main__":
    main()
