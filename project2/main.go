package main

import "fmt"

// 定义一个结构体（相当于自定义类型）
type Student struct {
	Name  string
	Age   int
	Score int
}

// 主函数：程序入口
func main() {
	fmt.Println("===== Go 入门小项目运行中 =====")

	// 1. 基础变量
	name := "小明"
	age := 18
	score := 95

	fmt.Printf("学生姓名：%s\n", name)
	fmt.Printf("年龄：%d\n", age)
	fmt.Printf("分数：%d\n", score)

	fmt.Println("---------------------------")

	// 2. 循环：从1数到5
	fmt.Println("开始数数：")
	for i := 1; i <= 5; i++ {
		fmt.Printf("数到：%d\n", i)
	}

	fmt.Println("---------------------------")

	// 3. 调用自定义函数
	total := add(10, 20)
	fmt.Printf("10 + 20 = %d\n", total)

	fmt.Println("---------------------------")

	// 4. 使用结构体
	stu := Student{
		Name:  "小红",
		Age:   19,
		Score: 98,
	}
	fmt.Println("结构体信息：", stu)

	// 调用结构体方法
	stu.ShowInfo()

	fmt.Println("===== 项目运行结束 =====")
}

// 普通函数：两数相加
func add(a int, b int) int {
	return a + b
}

// 结构体的方法
func (s Student) ShowInfo() {
	fmt.Printf("【学生详情】姓名：%s，年龄：%d，成绩：%d\n", s.Name, s.Age, s.Score)
}