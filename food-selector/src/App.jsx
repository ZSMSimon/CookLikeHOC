import { useEffect, useMemo, useState } from "react";
import "./styles.css";

const nutrientMeta = [["energy_kcal", "热量", "kcal", "#e94f37"], ["protein_g", "蛋白质", "g", "#2d6a4f"], ["fat_g", "脂肪", "g", "#e9a23b"], ["carbohydrate_g", "碳水", "g", "#4a6fa5"], ["sodium_mg", "钠", "mg", "#8059a8"]];
const imageOverrides = { "农家小炒肉（鸡蛋干版本）": "农家小炒肉(鸡蛋干版本).png", "农家小炒肉（鸡蛋干）": "农家小炒肉(鸡蛋干版本).png", "白灼虾（8 只）": "酱香小河虾.jpg" };
const canonical = (name = "") => name.replaceAll("（", "(").replaceAll("）", ")").replace(/\s+/g, "");
const format = (value) => Number.isInteger(value) ? String(value) : Number(value || 0).toFixed(1);

function DishImage({ dish }) {
  const override = imageOverrides[dish.name];
  const candidates = override ? [override] : [`${dish.name}.png`, `${dish.name}.jpg`, `${dish.name.replaceAll("（", "(").replaceAll("）", ")")}.png`, `${dish.name.replaceAll("（", "(").replaceAll("）", ")")}.jpg`];
  const [index, setIndex] = useState(0);
  return <img className="dish-photo" src={`/images/${candidates[index]}`} alt={dish.name} onError={() => index < candidates.length - 1 && setIndex(index + 1)} />;
}

export function App() {
  const [dishes, setDishes] = useState([]), [categories, setCategories] = useState(["全部"]), [activeCategory, setActiveCategory] = useState("全部"), [query, setQuery] = useState(""), [selected, setSelected] = useState([]), [activeDish, setActiveDish] = useState(null);
  useEffect(() => { fetch("/dishes.json").then((r) => r.json()).then((data) => {
    const nutrition = new Map(data.nutrition_per_100g.map((item) => [canonical(item.name), item]));
    const prepared = data.dish_information.map((dish) => { const fallback = nutrition.get(canonical(dish.name)); const nutrients = dish.nutrition_per_100g?.energy_kcal == null && fallback ? fallback : dish.nutrition_per_100g; return { ...dish, nutrition_per_100g: nutrients, category: fallback?.category || "其他" }; });
    setDishes(prepared); setCategories(["全部", ...new Set(prepared.map((dish) => dish.category))]);
    const defaults = prepared.filter((dish) => ["西红柿炒鸡蛋", "农家蒸蛋", "宫保鸡丁"].includes(dish.name)).map((dish) => ({ ...dish, grams: 100 })); setSelected(defaults); setActiveDish(defaults[0] || prepared[0]);
  }); }, []);
  const visible = useMemo(() => dishes.filter((dish) => (activeCategory === "全部" || dish.category === activeCategory) && dish.name.includes(query.trim())), [dishes, activeCategory, query]);
  const totals = useMemo(() => nutrientMeta.reduce((result, [key]) => ({ ...result, [key]: selected.reduce((sum, dish) => sum + ((dish.nutrition_per_100g?.[key] || 0) * dish.grams) / 100, 0) }), {}), [selected]);
  const addDish = (dish) => { setActiveDish(dish); setSelected((current) => current.some((item) => item.name === dish.name) ? current : [...current, { ...dish, grams: 100 }]); };
  const updateGrams = (name, grams) => setSelected((current) => current.map((dish) => dish.name === name ? { ...dish, grams: Math.max(10, Number(grams) || 10) } : dish));
  const removeDish = (name) => setSelected((current) => current.filter((dish) => dish.name !== name));
  return <main className="app-shell">
    <header className="topbar"><a className="wordmark" href="#top">食谱实验室 <span>· NUTRITION SELECTOR</span></a><p>每一口，都有据可循</p><div className="selection-count">已选 <b>{selected.length}</b> 项</div></header>
    <section className="hero" id="top"><div><p className="eyebrow">CHOOSE · COMPOSE · KNOW</p><h1>今天，<em>想吃得</em><br />更明白一点。</h1></div><p className="hero-note">选择菜品，调节实际食用克重。右侧将实时计算本餐营养构成。数据按报告标示的每 100g 营养成分换算。</p></section>
    <section className="workbench"><div className="catalog-panel"><div className="catalog-head"><div><p className="section-kicker">01 / 菜品目录</p><h2>挑选你的餐盘</h2></div><label className="search"><span>搜索</span><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="菜名 / 食材" /></label></div><nav className="filters" aria-label="菜品分类">{categories.map((category) => <button className={activeCategory === category ? "active" : ""} key={category} onClick={() => setActiveCategory(category)}>{category}</button>)}</nav><div className="dish-grid">{visible.map((dish) => { const isSelected = selected.some((item) => item.name === dish.name); return <article className={`dish-card ${isSelected ? "picked" : ""}`} key={dish.name} onClick={() => addDish(dish)}><DishImage dish={dish} /><div className="card-copy"><p>{dish.category}</p><h3>{dish.name}</h3><span>{dish.nutrition_per_100g?.energy_kcal ?? "—"} kcal / 100g</span></div><b className="add-mark">{isSelected ? "已选" : "加入"}</b></article>; })}</div>{!visible.length && <div className="empty">没有找到匹配菜品，换个关键词试试。</div>}</div>
      <aside className="nutrition-panel"><div className="panel-title"><div><p className="section-kicker">02 / 本餐营养</p><h2>餐盘刻度</h2></div><span>共 {selected.reduce((sum, dish) => sum + dish.grams, 0)}g</span></div><div className="energy-orbit"><span>热量总计</span><strong>{Math.round(totals.energy_kcal || 0)}</strong><small>kcal</small></div><div className="nutrient-list">{nutrientMeta.slice(1).map(([key, label, unit, color]) => <div className="nutrient-row" key={key}><div><span className="dot" style={{ backgroundColor: color }}></span><b>{label}</b><small>{format(totals[key] || 0)} {unit}</small></div><div className="meter"><i style={{ width: `${Math.min(100, ((totals[key] || 0) / (key === "sodium_mg" ? 2000 : 80)) * 100)}%`, backgroundColor: color }}></i></div></div>)}</div><div className="chosen-list"><div className="chosen-heading"><span>已选食物</span><span>克重</span></div>{selected.map((dish) => <div className="chosen-item" key={dish.name}><button onClick={() => setActiveDish(dish)}>{dish.name}</button><label><input aria-label={`${dish.name}克重`} type="number" min="10" step="10" value={dish.grams} onChange={(e) => updateGrams(dish.name, e.target.value)} /><small>g</small></label><button className="remove" aria-label={`移除${dish.name}`} onClick={() => removeDish(dish.name)}>移除</button></div>)}{!selected.length && <p className="blank-state">从左侧加入一道菜，开始计算。</p>}</div></aside></section>
    {activeDish && <section className="details"><div className="details-photo"><DishImage dish={activeDish} /></div><div className="details-copy"><p className="section-kicker">03 / 溯源卡</p><h2>{activeDish.name}</h2><dl><div><dt>味型</dt><dd>{activeDish.flavor}</dd></div><div><dt>最佳风味期</dt><dd>{activeDish.best_flavor_period}</dd></div><div><dt>烹饪方式</dt><dd>{activeDish.cooking_method}</dd></div></dl><p className="ingredients"><b>配料</b>{activeDish.ingredients}</p></div><div className="method"><b>制作工艺</b><p>{activeDish.production_process}</p></div></section>}
  </main>;
}
