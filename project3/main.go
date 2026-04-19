package main

import (
	"fmt"
	"sync"
	"time"
)

// ==================== 1. 接口 + 结构体（Go 面向对象核心）====================
// 定义一个任务接口
type Task interface {
	Execute() error // 必须实现 Execute 方法
	GetName() string
}

// 打印任务
type PrintTask struct {
	Name string
	Msg  string
}

// 计算任务
type CalcTask struct {
	Name  string
	Num   int
	Total int
}

// 实现 Task 接口（PrintTask）
func (p PrintTask) Execute() error {
	fmt.Printf("[打印任务] %s\n", p.Msg)
	return nil
}
func (p PrintTask) GetName() string {
	return p.Name
}

// 实现 Task 接口（CalcTask）
func (c *CalcTask) Execute() error {
	if c.Num <= 0 {
		return fmt.Errorf("数字必须大于0")
	}
	for i := 1; i <= c.Num; i++ {
		c.Total += i
	}
	return nil
}
func (c CalcTask) GetName() string {
	return c.Name
}

// ==================== 2. 并发 + 通道 + WaitGroup（Go 最大特色）====================
// 并发执行任务
func runTaskAsync(task Task, wg *sync.WaitGroup, resultChan chan<- string) {
	defer wg.Done() // 函数结束时通知 WaitGroup 完成

	start := time.Now()
	err := task.Execute()
	cost := time.Since(start)

	if err != nil {
		resultChan <- fmt.Sprintf("任务【%s】失败：%v", task.GetName(), err)
		return
	}

	// 如果是计算任务，显示结果
	if calc, ok := task.(*CalcTask); ok {
		resultChan <- fmt.Sprintf("任务【%s】完成，1~%d求和=%d，耗时：%v",
			task.GetName(), calc.Num, calc.Total, cost)
		return
	}

	resultChan <- fmt.Sprintf("任务【%s】完成，耗时：%v", task.GetName(), cost)
}

// ==================== 3. 主函数（程序入口）====================
func main() {
	fmt.Println("===== Go 核心特性演示项目 =====")

	// 1. 初始化模块（已提前说明）
	// 2. 创建任务列表
	tasks := []Task{
		PrintTask{Name: "欢迎消息", Msg: "你好，Go 语言！"},
		&CalcTask{Name: "1~10 求和", Num: 10},
		PrintTask{Name: "学习提示", Msg: "Go 并发超简单！"},
		&CalcTask{Name: "1~100 求和", Num: 100},
		&CalcTask{Name: "错误测试", Num: 0}, // 测试错误处理
	}

	// 3. 并发控制
	var wg sync.WaitGroup
	resultChan := make(chan string, len(tasks)) // 带缓冲通道

	// 4. 启动并发执行
	wg.Add(len(tasks))
	for _, t := range tasks {
		go runTaskAsync(t, &wg, resultChan) // 启动 goroutine（轻量级线程）
	}

	// 5. 异步关闭通道
	go func() {
		wg.Wait()
		close(resultChan)
	}()

	// 6. 接收并打印所有结果
	fmt.Println("\n【并发任务执行结果】")
	fmt.Println("---------------------------")
	for res := range resultChan {
		fmt.Println(res)
	}

	fmt.Println("\n===== 项目运行完毕，Go 特性全部演示完成 =====")
}