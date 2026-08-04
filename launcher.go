package main

import (
	"bufio"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"time"
)

func main() {
	fmt.Println("=========================================")
	fmt.Println("🤖 [Go 启动器] 正在初始化 QQ 机器人服务...")
	fmt.Println("=========================================")

	// 1. 【核心板块：路径控制】
	// 获取当前双击运行的 .exe 文件所在的绝对物理目录
	exePath, err := os.Executable()
	if err != nil {
		fmt.Printf("❌ 获取启动器路径失败: %v\n", err)
		waitForExit()
		return
	}
	currentDir := filepath.Dir(exePath)
	fmt.Printf("📂 当前运行目录: %s\n", currentDir)

	// 2. 拼接目标 Python 文件的绝对路径（假设 main.py 和 .exe 放在同一个文件夹）
	pythonScript := filepath.Join(currentDir, "main.py")

	// 检查 main.py 是否真的存在
	if _, err := os.Stat(pythonScript); os.IsNotExist(err) {
		fmt.Printf("❌ 错误：找不到 Python 启动文件！\n请确保 '%s' 和本启动器在同一个文件夹内。\n", pythonScript)
		waitForExit()
		return
	}

	// 3. 【核心板块：进程拉起】
	// 这里默认使用系统全局的 python 命令。
	// 如果你用了虚拟环境，可以改成 filepath.Join(currentDir, "venv", "Scripts", "python.exe")
	//cmd := exec.Command("python", "-u", pythonScript) // "-u" 参数非常重要：强制 Python 实时刷新日志输出，否则 Go 无法实时抓取
	//cmd := exec.Command(filepath.Join(currentDir, "venv", "Scripts", "python.exe"))

	// 3. 【核心板块：进程拉起】
	// 不再使用全局 python，而是动态锁定你项目目录下的 .venv 虚拟环境
	// Windows 系统的虚拟环境 Python 路径通常在: .venv\Scripts\python.exe
	pythonExecutable := filepath.Join(currentDir, ".venv", "Scripts", "python.exe")

	// 额外做个安全检查，防止找不到虚拟环境
	if _, err := os.Stat(pythonExecutable); os.IsNotExist(err) {
		fmt.Println("⚠️  未在当前目录下检测到 .venv 虚拟环境的 python.exe")
		fmt.Println("🌐 将尝试退回使用系统全局 Python...")
		pythonExecutable = "python" // 如果找不到虚拟环境，再降级使用全局命令
	} else {
		fmt.Println("✨ 已成功锁定本地 .venv 虚拟环境运行环境！")
	}

	// 传入虚拟环境的 python 绝对路径启动进程
	cmd := exec.Command(pythonExecutable, "-u", pythonScript)

	// ✨【新增修补代码】：强制 Python 进程使用 UTF-8 编码输出
	// 这样可以完美解决 1. 乱码问题  2. Emoji 表情导致的 GBK 崩溃问题
	cmd.Env = append(os.Environ(), "PYTHONIOENCODING=utf-8")

	// 4. 【核心板块：日志管道重定向】
	// 创建一个标准输出管道，让我们可以通过 Go 实时读取 Python 打印的 print()
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		fmt.Printf("❌ 创建日志管道失败: %v\n", err)
		waitForExit()
		return
	}
	cmd.Stderr = os.Stderr // 把 Python 的报错直接倒进 Go 的控制台

	// 5. 启动 Python 进程（Start 是异步的，不会阻塞主线程）
	fmt.Println("🚀 正在唤醒 Python 核心进程...")
	if err := cmd.Start(); err != nil {
		fmt.Printf("❌ Python 运行失败，请检查系统是否安装了 Python 并在环境变量中。\n报错原因: %v\n", err)
		waitForExit()
		return
	}

	fmt.Printf("📌 机器人进程已成功建立！[PID: %d]\n\n", cmd.Process.Pid)

	// 6. 【核心板块：协程并发应用】
	// 启动一个后台协程，专门用来死循环读取 Python 倒出来的日志，不影响主线程
	go func() {
		scanner := bufio.NewScanner(stdout)
		for scanner.Scan() {
			// 抓到一行 Python 的 print，就在前面加上 Go 的时间戳和炫酷前缀
			currentTime := time.Now().Format("2006-01-02 15:04:05")
			fmt.Printf("🐍 [%s][Python核心] %s\n", currentTime, scanner.Text())
		}
	}()

	// 7. 主线程阻塞在这里，等待 Python 进程自己结束（比如机器人崩溃或主动退出）
	err = cmd.Wait()
	if err != nil {
		fmt.Printf("\n⚠️  Python 进程已结束或异常退出: %v\n", err)
	} else {
		fmt.Println("\n✅ Python 进程已正常安全关闭。")
	}

	// 防止黑色 CMD 窗口双击时立刻闪退
	waitForExit()
}

// 封装一个防止闪退的函数
func waitForExit() {
	fmt.Println("\n=========================================")
	fmt.Println("⌨️  按 [回车键(Enter)] 退出启动器...")
	fmt.Println("=========================================")
	var placeholder string
	fmt.Scanln(&placeholder) // 阻塞，等回车
}
