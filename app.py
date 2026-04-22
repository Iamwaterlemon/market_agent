import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="Market Agent", page_icon="📈", layout="wide")

st.title("📈 Market Agent - 股市分析智能体")


def get_page():
    return st.query_params.get("page", "dashboard")


def tab_dashboard():
    st.header("仪表板")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("今日推荐", "15", "+3")

    with col2:
        st.metric("热点股票", "8", "+2")

    with col3:
        st.metric("低估机会", "5", "-1")

    with col4:
        st.metric("市场上涨", "32%", "-5%")

    st.divider()

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("热门股票")
        from data.fetcher.market_api import market_api
        hot = market_api.get_hot_stocks()
        if hot:
            df = pd.DataFrame(hot[:20])
            st.dataframe(
                df[['代码', '股票名称', '最新价', '涨跌幅', '热度']].rename(columns={
                    '代码': '代码', '股票名称': '名称', '最新价': '价格', '涨跌幅': '涨跌幅%', '热度': '热度'
                }),
                width="stretch"
            )

    with col2:
        st.subheader("市场概况")
        market = market_api.get_market_turnover()
        if market:
            st.metric("总成交额", f"{market['total_amount']/1e8:.1f}亿")
            st.metric("上涨", market['up_count'])
            st.metric("下跌", market['down_count'])


def tab_selection():
    st.header("选股结果")

    date = st.sidebar.date_input("日期", datetime.now().date())
    limit = st.sidebar.slider("显示数量", 10, 100, 20)

    from data.storage.db import db
    results = db.fetch_all(
        "SELECT * FROM selection_records ORDER BY final_score DESC LIMIT ?",
        (limit,)
    )

    if results:
        df = pd.DataFrame(results)
        st.dataframe(
            df[['code', 'final_score', 'tech_score', 'fund_score', 'social_score', 'supply_demand_score', 'recommendation']],
            width="stretch"
        )
    else:
        st.info("暂无选股数据，请先运行选股")


def tab_stock_detail():
    st.header("个股详情")

    code = st.text_input("股票代码", "600519")

    if code:
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("技术分析")
            from data.fetcher.market_api import market_api
            from analysis.technical.indicator import tech_indicator

            df = market_api.get_kline(code, days=120)
            if not df.empty:
                df = tech_indicator.calculate(df)
                indicators = tech_indicator.get_latest(df)

                st.write("**MACD**", indicators.get('macd_cross', 'N/A'))
                st.write("**KDJ**", indicators.get('kdj_status', 'N/A'))
                st.write("**趋势**", indicators.get('trend', 'N/A'))

                st.line_chart(df[['close', 'ma20', 'ma60']].dropna())

        with col2:
            st.subheader("基本面")
            from data.fetcher.financial_api import financial_api

            fin = financial_api.get_financial_data(code)
            if fin:
                st.write("ROE", fin.get('roe', 'N/A'))
                st.write("净利润增速", fin.get('profit_growth', 'N/A'))
                st.write("营收增速", fin.get('revenue_growth', 'N/A'))

            val = financial_api.get_valuation(code)
            if val:
                st.write("PE", val.get('pe', 'N/A'))
                st.write("PB", val.get('pb', 'N/A'))
                st.write("市值", f"{val.get('market_cap', 0)/1e8:.1f}亿")


def tab_social():
    code = st.text_input("股票代码", "600519")

    if code:
        from analysis.social.crawler import social_crawler

        with st.spinner("爬取中..."):
            posts = social_crawler.xueqiu_comments(code)

        if posts:
            st.success(f"获取 {len(posts)} 条帖子")
            for i, p in enumerate(posts[:10]):
                # 兼容所有情况：文本 / 字典
                text = p.get('text') or p.get('description') or p.get('content') or '无内容'
                
                # 修复核心：先判断 user 是不是字典
                user_info = p.get('user', '匿名')
                if isinstance(user_info, dict):
                    user = user_info.get('screen_name', '匿名')
                else:
                    user = user_info

                created_at = p.get('created_at', '')
                
                with st.expander(f"{user} - {created_at}"):
                    st.write(text)
        else:
            st.info("暂无舆情数据")


def tab_backtest():
    st.header("回测分析")

    st.info("请运行 run_backtest.py 进行回测")

    st.code("python run_backtest.py", language="bash")

    st.divider()

    from data.storage.db import db

    results = db.fetch_all("""
        SELECT selection_date, COUNT(*) as count, AVG(final_score) as avg_score
        FROM selection_records
        GROUP BY selection_date
        LIMIT 30
    """)

    if results:
        df = pd.DataFrame(results)
        st.line_chart(df.set_index('selection_date')['avg_score'])


def tab_execution():
    st.header("📋 执行计划")

    from config.settings import settings

    col1, col2 = st.columns([3, 1])

    with col1:
        st.subheader("当前权重配置")
        st.write(f"技术面 * {settings.TECHNICAL_WEIGHT} | 基本面 * {settings.FUNDAMENTAL_WEIGHT} | 舆情 * {settings.SOCIAL_WEIGHT} | 供需 * {settings.SUPPLY_DEMAND_WEIGHT}")

    with col2:
        if st.button("▶ 一键执行选股", type="primary"):
            with st.spinner("执行选股中..."):
                try:
                    from strategy.selector import stock_selector
                    from config.settings import settings

                    universe = settings.TRACKED_STOCKS
                    if not universe:
                        universe = ['000001', '600000', '600519', '000858', '300750', '601318', '600036', '000333']

                    results = stock_selector.select(universe)
                    recommendations = stock_selector.get_recommendations(results, limit=20)

                    from learning.execution_logger import execution_logger
                    weights = {
                        'technical': settings.TECHNICAL_WEIGHT,
                        'fundamental': settings.FUNDAMENTAL_WEIGHT,
                        'social': settings.SOCIAL_WEIGHT,
                        'supply_demand': settings.SUPPLY_DEMAND_WEIGHT
                    }
                    market_context = execution_logger.get_market_context()
                    execution_logger.log_execution(universe, recommendations, weights, market_context)

                    from data.storage.db import db
                    for r in recommendations:
                        db.insert('selection_records', r)

                    from learning.price_tracker import price_tracker
                    price_tracker.track_recommendations(recommendations)

                    st.success(f"选股完成！推荐了 {len(recommendations)} 只股票")
                except Exception as e:
                    st.error(f"执行失败: {e}")

    st.divider()

    st.subheader("执行历史")

    from learning.execution_logger import execution_logger
    history = execution_logger.get_execution_history(limit=20)

    if history:
        df = pd.DataFrame(history)
        st.dataframe(
            df[['execution_date', 'universe_size', 'recommendations_count', 'status']],
            width="stretch"
        )
    else:
        st.info("暂无执行历史")


def tab_holdings():
    st.header("📊 持仓追踪")

    col1, col2, col3, col4 = st.columns(4)

    from learning.price_tracker import price_tracker
    summary = price_tracker.get_tracking_summary()

    with col1:
        st.metric("总追踪", summary.get('total', 0))

    with col2:
        st.metric("持仓中", summary.get('holding', 0))

    with col3:
        st.metric("已验证", summary.get('verified', 0))

    with col4:
        st.metric("平均收益", f"{summary.get('avg_return', 0):.2f}%")

    st.divider()

    col1, col2 = st.columns([3, 1])

    with col1:
        holding_days = st.slider("持仓天数", 30, 180, 90)

    with col2:
        if st.button("🔄 更新价格", type="secondary"):
            with st.spinner("更新中..."):
                count = price_tracker.update_prices()
                st.success(f"更新了 {count} 只股票的价格")

    col1, col2 = st.columns([3, 1])

    with col1:
        status_filter = st.selectbox("状态", ["all", "holding", "stopped_loss", "stopped_gain", "manual_close", "verified"])

    with col2:
        if st.button("✅ 验证收益", type="primary"):
            with st.spinner("验证中..."):
                verified = price_tracker.verify_returns(holding_days=holding_days)
                st.success(f"验证了 {len(verified)} 只股票")

                if verified:
                    from learning.feedback_engine import feedback_engine
                    for v in verified:
                        feedback_engine.calculate_feedback(
                            code=v['code'],
                            actual_return=v['return_pct'],
                            holding_days=v['holding_days']
                        )
                    st.success("已生成反馈记录")

    st.divider()

    holdings = price_tracker.get_holdings() if status_filter == "all" else price_tracker.get_holdings(status_filter)

    if holdings:
        df = pd.DataFrame(holdings)
        st.dataframe(
            df[['execution_date', 'code', 'name', 'entry_price', 'current_price', 'return_pct', 'holding_days', 'status']],
            width="stretch"
        )
    else:
        st.info("暂无持仓数据")

    st.divider()

    with st.expander("手动平仓"):
        col1, col2, col3 = st.columns(3)
        with col1:
            close_code = st.text_input("股票代码")
        with col2:
            close_date = st.date_input("建仓日期", datetime.now().date())
        with col3:
            close_price = st.number_input("当前价格", min_value=0.0, value=0.0)

        if st.button("手动平仓"):
            if close_code and close_price > 0:
                success = price_tracker.manual_close(close_code, close_date.isoformat(), close_price)
                if success:
                    st.success(f"已平仓 {close_code}")


def tab_feedback():
    st.header("🔄 反馈学习")

    from learning.feedback_engine import feedback_engine
    summary = feedback_engine.get_feedback_summary()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("总记录", summary.get('total_records', 0))

    with col2:
        st.metric("正反馈", summary.get('positive_count', 0))

    with col3:
        st.metric("负反馈", summary.get('negative_count', 0))

    with col4:
        st.metric("累计得分", summary.get('total_score', 0))

    col1, col2, col3, st.columns(3)

    with col1:
        st.metric("胜率", f"{summary.get('win_rate', 0):.1f}%")

    with col2:
        st.metric("交易次数", summary.get('total_trades', 0))

    with col3:
        st.metric("验证周期", "90天")

    st.divider()

    from learning.feedback_engine import feedback_engine
    recent = feedback_engine.get_recent_performance(days=30)

    st.subheader("最近30天表现")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("交易数", recent.get('total', 0))
    with col2:
        st.metric("盈利", recent.get('positive', 0))
    with col3:
        st.metric("亏损", recent.get('negative', 0))
    with col4:
        st.metric("得分", recent.get('score', 0))

    st.divider()

    col1, col2 = st.columns([3, 1])

    with col1:
        st.subheader("反馈记录")
    with col2:
        if st.button("⚡ 立即优化权重", type="primary"):
            with st.spinner("优化中..."):
                from learning.weight_optimizer import weight_optimizer
                new_weights = weight_optimizer.update_weights_from_feedback()
                st.success(f"权重已更新: 技术{new_weights['technical']}, 基本面{new_weights['fundamental']}, 舆情{new_weights['social']}, 供需{new_weights['supply_demand']}")

    history = feedback_engine.get_feedback_history(limit=50)

    if history:
        df = pd.DataFrame(history)
        st.dataframe(
            df[['created_at', 'code', 'feedback_type', 'reward_score', 'actual_return', 'reason']],
            width="stretch"
        )
    else:
        st.info("暂无反馈记录，请先执行选股并验证持仓")


def tab_weights():
    st.header("⚙️ 权重管理")

    from learning.weight_optimizer import weight_optimizer

    current = weight_optimizer.get_current_weights()

    active = weight_optimizer.get_active_weights()
    version = active['version'] if active else 1

    st.subheader(f"当前版本: v{version}")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("权重配置")
        tech = st.slider("技术面", 0.05, 0.40, current.get('technical', 0.15), 0.01)
        fund = st.slider("基本面", 0.10, 0.50, current.get('fundamental', 0.30), 0.01)
        social = st.slider("舆情面", 0.10, 0.50, current.get('social', 0.30), 0.01)
        supply = st.slider("供需面", 0.05, 0.40, current.get('supply_demand', 0.25), 0.01)

    with col2:
        st.subheader("权重可视化")
        st.progress(tech, text=f"技术面: {tech}")
        st.progress(fund, text=f"基本面: {fund}")
        st.progress(social, text=f"舆情面: {social}")
        st.progress(supply, text=f"供需面: {supply}")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("💾 保存当前权重", type="primary"):
            weights = {
                'technical': tech,
                'fundamental': fund,
                'social': social,
                'supply_demand': supply
            }
            weight_optimizer.save_weights(weights, is_active=True)
            st.success("权重已保存")

    with col2:
        if st.button("🔄 重置默认"):
            default = weight_optimizer.reset_to_default()
            st.success("已重置为默认权重")

    with col3:
        if st.button("🧠 自动优化"):
            optimal = weight_optimizer.calculate_optimal_weights()
            st.success(f"已计算最优权重: {optimal}")

    st.divider()

    st.subheader("权重历史")

    history = weight_optimizer.db.fetch_all("""
        SELECT version, technical_weight, fundamental_weight, social_weight,
               supply_demand_weight, win_rate, total_return, created_at
        FROM model_weights
        ORDER BY version DESC
        LIMIT 20
    """)

    if history:
        df = pd.DataFrame(history)
        st.dataframe(
            df[['version', 'technical_weight', 'fundamental_weight', 'social_weight', 'supply_demand_weight', 'win_rate', 'total_return', 'created_at']],
            width="stretch"
        )


def tab_knowledge():
    st.header("🧠 知识库 (RAG)")

    from learning.rag_system import rag_system

    stats = rag_system.get_knowledge_stats()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("经验案例", stats.get('total_cases', 0))

    with col2:
        st.metric("成功模式", stats.get('success_cases', 0))

    with col3:
        st.metric("RAG可用", "是" if hasattr(rag_system, 'collection') and rag_system.collection else "否")

    st.divider()

    st.subheader("智能检索")
    query = st.text_input("搜索问题", placeholder="例如: 当前市场震荡哪些权重表现更好?")

    if query:
        with st.spinner("检索中..."):
            results = rag_system.search_similar(query, limit=5)

        if results:
            for r in results:
                with st.expander(f"案例: {r.get('title', '')}"):
                    st.write(r.get('content', ''))
                    st.write(f"收益: {r.get('return_pct')}% | 胜负: {'胜' if r.get('win') else '负'}")
        else:
            st.info("未找到相似案例")

    st.divider()

    col1, col2 = st.columns([3, 1])

    with col1:
        st.subheader("最近案例")

    with col2:
        if st.button("📊 生成报告"):
            insights = rag_system.generate_insights()
            st.info(insights)

    recent = rag_system.get_recent_cases(limit=20)

    if recent:
        df = pd.DataFrame(recent)
        st.dataframe(
            df[['case_type', 'title', 'outcome', 'return_pct', 'win', 'created_at']],
            width="stretch"
        )


pages = {
    "仪表板": tab_dashboard,
    "选股结果": tab_selection,
    "个股详情": tab_stock_detail,
    "舆情分析": tab_social,
    "回测分析": tab_backtest,
    "执行计划": tab_execution,
    "持仓追踪": tab_holdings,
    "反馈学习": tab_feedback,
    "权重管理": tab_weights,
    "知识库": tab_knowledge,
}

st.sidebar.title("导航")
selection = st.sidebar.radio("页面", list(pages.keys()))

pages[selection]()

st.sidebar.divider()
st.sidebar.caption(f"Market Agent v2.0 | {datetime.now().strftime('%Y-%m-%d')}")
