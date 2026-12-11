/**
 * Mermaid 智能加载器
 * 检测页面是否包含 Mermaid 图表，如果有则动态加载 Mermaid 库并渲染
 */
(function() {
    'use strict';

    // 取文章正文容器，与 MathJax 加载器保持同一选择器
    function getArticleEl() {
        return document.querySelector('.article.prose, .entry-content, #content');
    }

    // 收集正文内的 Mermaid 图表节点
    function getMermaidNodes() {
        var article = getArticleEl();
        if (!article) return [];
        return Array.prototype.slice.call(article.querySelectorAll('.mermaid'));
    }

    // 页面是否包含 Mermaid 图表
    function hasMermaid() {
        return getMermaidNodes().length > 0;
    }

    // 动态加载 Mermaid 库并渲染图表
    function loadMermaid() {
        console.log('检测到 Mermaid 图表，开始加载 Mermaid...');

        var script = document.createElement('script');
        script.src = 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js';
        script.async = true;

        script.onload = function() {
            console.log('Mermaid 库加载成功，开始渲染图表...');
            if (!window.mermaid) return;

            window.mermaid.initialize({
                startOnLoad: false,
                theme: 'default',
                securityLevel: 'loose',
                flowchart: { useMaxWidth: true, htmlLabels: true }
            });

            window.mermaid.run({ nodes: getMermaidNodes() })
                .then(function() {
                    console.log('Mermaid 渲染完成');
                    document.dispatchEvent(new CustomEvent('mermaidReady'));
                })
                .catch(function(error) {
                    console.error('Mermaid 渲染失败:', error);
                });
        };

        script.onerror = function() {
            console.error('Mermaid 库加载失败');
        };

        document.head.appendChild(script);
    }

    function init() {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', init);
            return;
        }

        if (hasMermaid()) {
            loadMermaid();
        } else {
            console.log('未检测到 Mermaid 图表，跳过 Mermaid 加载');
        }
    }

    init();
})();
