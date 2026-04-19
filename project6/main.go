package main

import (
	"context"
	"html/template"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

// 个人信息（你可以改成自己的）
type Profile struct {
	Name        string
	Job         string
	Email       string
	Github      string
	Skill1      string
	Skill2      string
	Skill3      string
	Skill4      string
	Intro       string
	Projects    []Project
	Internships []Internship
}

type Project struct {
	Name        string
	Desc        string
	Tech        string
}

type Internship struct {
	Company     string
	Position    string
	Duration    string
	Description string
	Achievements []string
}

// 渲染模板
func renderTemplate(w http.ResponseWriter, tmpl string, data interface{}) {
	t, err := template.ParseFiles("templates/" + tmpl)
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	t.Execute(w, data)
}

func main() {
	// 个人数据
	me := Profile{
		Name:   "你的名字",
		Job:    "后端开发工程师 / 自学 Go 开发者",
		Email:  "your@email.com",
		Github: "https://github.com/yourname",
		Skill1: "Go 语言",
		Skill2: "Web 开发",
		Skill3: "API 服务",
		Skill4: "自学能力强",
		Intro: `热爱编程、喜欢用代码解决问题，
		专注学习 Go 后端开发，正在打造自己的技术作品。`,

		Projects: []Project{
			{
				Name: "Go 个人博客",
				Desc: "使用 Go 原生开发的电子简历 + 博客系统",
				Tech: "Go + HTML + CSS",
			},
			{
				Name: "TODO 任务管理",
				Desc: "简单的增删改查任务工具",
				Tech: "Go + 内存存储",
			},
			{
				Name: "接口服务",
				Desc: "用户管理 + 并发处理 API",
				Tech: "Go + HTTP",
			},
		},
		Internships: []Internship{
			{
				Company:     "某某科技有限公司",
				Position:    "后端开发实习生",
				Duration:    "2024.06 - 2024.09",
				Description: "参与公司核心业务系统的后端开发与维护",
				Achievements: []string{
					"独立完成了用户权限管理模块的开发",
					"优化了数据库查询，使接口响应速度提升 30%",
					"参与编写了 20+ 个 RESTful API 接口",
				},
			},
			{
				Company:     "互联网创新工作室",
				Position:    "Go 开发实习生",
				Duration:    "2024.01 - 2024.05",
				Description: "负责微服务架构下的服务开发与单元测试",
				Achievements: []string{
					"使用 Go 语言开发了 3 个微服务模块",
					"编写了完整的单元测试，覆盖率达到 85%",
					"参与了代码审查，学习并实践了团队开发规范",
				},
			},
		},
	}

	// 路由
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		renderTemplate(w, "index.html", me)
	})

	http.HandleFunc("/about", func(w http.ResponseWriter, r *http.Request) {
		renderTemplate(w, "about.html", me)
	})

	http.HandleFunc("/projects", func(w http.ResponseWriter, r *http.Request) {
		renderTemplate(w, "projects.html", me)
	})

	http.HandleFunc("/internships", func(w http.ResponseWriter, r *http.Request) {
		renderTemplate(w, "internships.html", me)
	})

	// 静态文件目录
	http.Handle("/static/", http.StripPrefix("/static/", http.FileServer(http.Dir("static_source"))))

	// 启动服务
	server := &http.Server{Addr: ":8888"}

	go func() {
		log.Println("✅ 个人简历网站已启动：http://localhost:8888")
		if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("启动失败：%v", err)
		}
	}()

	// 优雅关闭
	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit
	log.Println("正在关闭服务...")

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	server.Shutdown(ctx)
	log.Println("✅ 已安全退出")
}