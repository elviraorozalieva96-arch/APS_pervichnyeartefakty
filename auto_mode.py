import tkinter as tk
from tkinter import ttk
import random
import heapq
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# 1. Классы модели


class Request:
    def __init__(self, req_id, source_id, arrival_time):
        self.req_id = req_id
        self.source_id = source_id
        self.arrival_time = arrival_time
        self.start_time = 0
        self.end_time = 0

class Engineer:
    def __init__(self, eng_id):
        self.eng_id = eng_id
        self.busy = False
        self.current_req = None
        self.total_busy_time = 0.0

class Queue:
    def __init__(self, capacity):
        self.capacity = capacity
        self.requests = []
        self.active_package = []

    def is_full(self):
        return len(self.requests) >= self.capacity

    def put(self, req):
        self.requests.append(req)

    def get_next_for_package(self):
        if self.active_package:
            return self.active_package.pop(0)
        if not self.requests:
            return None
        min_source_id = min(r.source_id for r in self.requests)
        self.active_package = [r for r in self.requests if r.source_id == min_source_id]
        self.requests = [r for r in self.requests if r.source_id != min_source_id]
        return self.active_package.pop(0)


# 2. Ядро симуляций


class SimulationModel:
    def __init__(self, num_engineers=2, queue_capacity=3, arrival_mean=2.0, service_min=5.0, service_max=15.0):
        self.num_engineers = num_engineers
        self.queue = Queue(queue_capacity)
        self.engineers = [Engineer(i) for i in range(1, num_engineers + 1)]
        
        self.arrival_mean = arrival_mean
        self.service_min = service_min
        self.service_max = service_max
        
        self.current_time = 0.0
        self.event_queue = []
        self.req_counter = 0
        
        # Статистика
        self.total_reqs = 0
        self.total_rejects = 0
        self.wait_times = []      # Для расчета среднего ожидания
        self.service_times = []   # Для расчета среднего обслуживания
        
        self._schedule_event(self._generate_arrival_time(), "ARRIVAL", {"source": random.randint(1, 3)})

    def _generate_arrival_time(self):
        return self.current_time + random.expovariate(1.0 / self.arrival_mean)

    def _generate_service_time(self):
        return random.uniform(self.service_min, self.service_max)

    def _schedule_event(self, time, event_type, data):
        heapq.heappush(self.event_queue, (time, event_type, data))

    def run(self, max_time=1000.0):
        while self.current_time < max_time and self.event_queue:
            self.current_time, event_type, data = heapq.heappop(self.event_queue)
            
            if event_type == "ARRIVAL":
                self.process_arrival(data["source"])
            elif event_type == "END_SERVICE":
                self.process_end_service(data["eng_id"])

    def process_arrival(self, source_id):
        self.req_counter += 1
        self.total_reqs += 1
        new_req = Request(self.req_counter, source_id, self.current_time)
        
        self._schedule_event(self._generate_arrival_time(), "ARRIVAL", {"source": random.randint(1, 3)})

        if self.queue.is_full():
            self.total_rejects += 1
        else:
            self.queue.put(new_req)
            self.try_assign_engineer()

    def process_end_service(self, eng_id):
        engineer = next(e for e in self.engineers if e.eng_id == eng_id)
        req = engineer.current_req
        
        # Сбор статистики
        req.end_time = self.current_time
        self.wait_times.append(req.start_time - req.arrival_time)
        self.service_times.append(req.end_time - req.start_time)
        
        engineer.busy = False
        engineer.current_req = None
        engineer.total_busy_time += (req.end_time - req.start_time)
        
        self.try_assign_engineer()

    def try_assign_engineer(self):
        free_engineer = None
        for eng in self.engineers:
            if not eng.busy:
                free_engineer = eng
                break
        if not free_engineer: return

        req = self.queue.get_next_for_package()
        if req:
            free_engineer.busy = True
            free_engineer.current_req = req
            req.start_time = self.current_time
            
            service_time = self._generate_service_time()
            self._schedule_event(self.current_time + service_time, "END_SERVICE", {"eng_id": free_engineer.eng_id})

    # Методы для получения результатов
    def get_results(self):
        avg_wait = sum(self.wait_times) / len(self.wait_times) if self.wait_times else 0
        avg_service = sum(self.service_times) / len(self.service_times) if self.service_times else 0
        reject_prob = self.total_rejects / self.total_reqs if self.total_reqs else 0
        
        # Дисперсия 
        var_wait = sum((x - avg_wait) ** 2 for x in self.wait_times) / len(self.wait_times) if self.wait_times else 0
        
        # Загрузка приборов
        utilization = sum(e.total_busy_time for e in self.engineers) / (self.current_time * self.num_engineers)
        
        return {
            "total": self.total_reqs,
            "rejects": self.total_rejects,
            "reject_prob": reject_prob,
            "avg_wait": avg_wait,
            "var_wait": var_wait,
            "avg_service": avg_service,
            "utilization": utilization
        }


# 3. Интерфейс и графики


class AutoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Автоматический режим (ОР1) - Вариант 9")
        self.root.geometry("1200x800")

        # Панель управления
        control_frame = tk.Frame(root, pady=10)
        control_frame.pack(fill=tk.X)

        tk.Button(control_frame, text="Запустить анализ (1000 заявок)", font=("Arial", 12, "bold"), 
                  command=self.run_analysis).pack(side=tk.LEFT, padx=10)

        # Таблица результатов
        columns = ("param", "value")
        self.tree = ttk.Treeview(root, columns=columns, show="headings", height=8)
        self.tree.heading("param", text="Параметр системы")
        self.tree.heading("value", text="Значение")
        self.tree.column("param", width=400)
        self.tree.column("value", width=200)
        self.tree.pack(fill=tk.X, padx=10, pady=10)

        # Фрейм для графиков
        self.graph_frame = tk.Frame(root)
        self.graph_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def run_analysis(self):
        # Очищаем старые данные
        for item in self.tree.get_children():
            self.tree.delete(item)
        for widget in self.graph_frame.winfo_children():
            widget.destroy()

        # Запускаем симуляцию с разными параметрами
        engineers_range = [1, 2, 3, 4, 5]
        queue_range = [2, 5, 10, 20]
        
        reject_data = {q: [] for q in queue_range}
        wait_data = {q: [] for q in queue_range}
        
        # Для таблицы (берем один оптимальный вариант)
        sim = SimulationModel(num_engineers=5, queue_capacity=7)
        sim.run(max_time=2000.0)
        res = sim.get_results()

        # Заполняем таблицу
        self.tree.insert("", "end", values=("Всего сгенерировано заявок", res["total"]))
        self.tree.insert("", "end", values=("Всего отказов (Д1ОО5)", res["rejects"]))
        self.tree.insert("", "end", values=("Вероятность отказа", f"{res['reject_prob']*100:.2f} %"))
        self.tree.insert("", "end", values=("Среднее время ожидания", f"{res['avg_wait']:.2f} сек"))
        self.tree.insert("", "end", values=("Дисперсия времени ожидания", f"{res['var_wait']:.2f}"))
        self.tree.insert("", "end", values=("Среднее время обслуживания", f"{res['avg_service']:.2f} сек"))
        self.tree.insert("", "end", values=("Загрузка инженеров (Кисп)", f"{res['utilization']*100:.2f} %"))

        # Построение графиков
         
        # Мы прогоняем симуляцию для разного числа инженеров
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

        for eng_count in engineers_range:
            probs = []
            waits = []
            for q_cap in queue_range:
                model = SimulationModel(num_engineers=eng_count, queue_capacity=q_cap)
                model.run(max_time=1000.0)
                r = model.get_results()
                probs.append(r['reject_prob'] * 100)
                waits.append(r['avg_wait'])
            
            ax1.plot(queue_range, probs, marker='o', label=f'{eng_count} инженера')
            ax2.plot(queue_range, waits, marker='s', label=f'{eng_count} инженера')

        ax1.set_title("Вероятность отказа (%)")
        ax1.set_xlabel("Размер буфера (мест)")
        ax1.axhline(y=10, color='r', linestyle='--', label='Допустимый порог (10%)')
        ax1.legend()
        ax1.grid(True)

        ax2.set_title("Среднее время ожидания (сек)")
        ax2.set_xlabel("Размер буфера (мест)")
        ax2.legend()
        ax2.grid(True)

        plt.tight_layout()
        
        # Встраиваем графики в окно Tkinter
        canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoApp(root)
    root.mainloop()
