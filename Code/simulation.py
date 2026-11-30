import tkinter as tk
from tkinter import ttk
import random
import heapq


# 1.Классы бизнес домена


class Request:
    def __init__(self, req_id, source_id, arrival_time):
        self.req_id = req_id
        self.source_id = source_id
        self.arrival_time = arrival_time

class Engineer:
    def __init__(self, eng_id):
        self.eng_id = eng_id
        self.busy = False
        self.current_req = None

class Queue:
    def __init__(self, capacity):
        self.capacity = capacity
        self.requests = []
        self.active_package = [] # Для правила Д2Б5

    def is_full(self):
        return len(self.requests) >= self.capacity

    def put(self, req):
        self.requests.append(req)

    def get_next_for_package(self):
        if self.active_package:
            return self.active_package.pop(0)
        
        if not self.requests:
            return None

        # Ищем приоритетный источник 
        min_source_id = min(r.source_id for r in self.requests)
        
        # Формируем пакет из всех заявок этого источника 
        self.active_package = [r for r in self.requests if r.source_id == min_source_id]
        # Удаляем их из общей очереди
        self.requests = [r for r in self.requests if r.source_id != min_source_id]
        
        return self.active_package.pop(0)


# 2. Ядро симуляций

class SimulationModel:
    def __init__(self, num_engineers=2, queue_capacity=3, arrival_mean=10.0, service_min=5.0, service_max=15.0):
        self.num_engineers = num_engineers
        self.queue = Queue(queue_capacity)
        self.engineers = [Engineer(i) for i in range(1, num_engineers + 1)]
        
        # Параметры законов распределения
        self.arrival_mean = arrival_mean
        self.service_min = service_min
        self.service_max = service_max
        
        self.current_time = 0.0
        self.event_queue = [] # Календарь событий
        self.req_counter = 0
        
        # Статистика
        self.rejects = 0
        self.calendar_log = [] # Таблица для экрана
        
        # Планируем первое событие
        self._schedule_event(self._generate_arrival_time(), "ARRIVAL", {"source": 1})

    def _generate_arrival_time(self):
        # ИЗ1: Пуассоновский поток 
        return self.current_time + random.expovariate(1.0 / self.arrival_mean)

    def _generate_service_time(self):
        # ПЗ2: Равномерное распределение
        return random.uniform(self.service_min, self.service_max)

    def _schedule_event(self, time, event_type, data):
        heapq.heappush(self.event_queue, (time, event_type, data))

    def log_event(self, event_desc):
        time_str = f"{self.current_time:.1f}"
        q_str = ", ".join([f"Кл{r.source_id}" for r in self.queue.requests]) or "Пусто"
        pkg_str = ", ".join([f"Кл{r.source_id}" for r in self.queue.active_package]) or "Нет"
        eng_str = " | ".join([f"И{eng.eng_id}:{'Занят' if eng.busy else 'Свободен'}" for eng in self.engineers])
        
        self.calendar_log.append((time_str, event_desc, q_str, pkg_str, eng_str, str(self.rejects)))

    def step(self):
        if not self.event_queue:
            return False

        
        self.current_time, event_type, data = heapq.heappop(self.event_queue)
        
        # Пропускаем события, которые устарели (например, если мы изменили параметры)
        if self.current_time > 500: # Ограничитель, чтобы не уйти в бесконечность
            return False

        #  Обработка событий
        if event_type == "ARRIVAL":
            self.process_arrival(data["source"])
        elif event_type == "END_SERVICE":
            self.process_end_service(data["eng_id"])

        return True

    def process_arrival(self, source_id):
        self.req_counter += 1
        new_req = Request(self.req_counter, source_id, self.current_time)
        
        # Планируем следующее прихождение (ИЗ1)
        self._schedule_event(self._generate_arrival_time(), "ARRIVAL", {"source": random.randint(1, 3)})

        # Д1ОО5: Отказ, если очередь полна
        if self.queue.is_full():
            self.rejects += 1
            self.log_event(f"ОТКАЗ! (Д1ОО5) Клиент {source_id} ушел")
        else:
            self.queue.put(new_req) # Д1О32
            self.log_event(f"Приход клиента {source_id} (в очередь)")
            self.try_assign_engineer()

    def process_end_service(self, eng_id):
        engineer = next(e for e in self.engineers if e.eng_id == eng_id)
        engineer.busy = False
        engineer.current_req = None
        self.log_event(f"Инженер {eng_id} закончил работу")
        
        # Триггер: ищем кому отдать следующую заявку
        self.try_assign_engineer()

    def try_assign_engineer(self):
        # Д2П1: Ищем первого свободного инженера по номеру
        free_engineer = None
        for eng in self.engineers:
            if not eng.busy:
                free_engineer = eng
                break
        
        if not free_engineer:
            return # Все заняты

        # Берем заявку из буфера (с учетом пакетов Д2Б5)
        req = self.queue.get_next_for_package()
        
        if req:
            # Назначаем на прибор
            free_engineer.busy = True
            free_engineer.current_req = req
            service_time = self._generate_service_time() # ПЗ2
            
            self.log_event(f"Инженер {free_engineer.eng_id} взял Клиента {req.source_id}")
            
            # Планируем освобождение инженера
            self._schedule_event(self.current_time + service_time, "END_SERVICE", {"eng_id": free_engineer.eng_id})



# 3. Интерфейс


class SimulationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Имитационная модель СМО - Вариант 9 (Пошаговый режим ОД3)")
        self.root.geometry("1100x600")

        # Панель управления 
        control_frame = tk.Frame(root, pady=10)
        control_frame.pack(fill=tk.X)

        tk.Button(control_frame, text="Сделать шаг (Step)", font=("Arial", 12, "bold"), command=self.make_step).pack(side=tk.LEFT, padx=10)
        tk.Button(control_frame, text="Сбросить (Reset)", font=("Arial", 12), command=self.reset_model).pack(side=tk.LEFT, padx=10)

        # Календарь событий
        columns = ("time", "event", "queue", "package", "engineers", "rejects")
        self.tree = ttk.Treeview(root, columns=columns, show="headings", height=20)
        
        self.tree.heading("time", text="Время")
        self.tree.heading("event", text="Событие")
        self.tree.heading("queue", text="Очередь (Буфер)")
        self.tree.heading("package", text="Активный пакет (Д2Б5)")
        self.tree.heading("engineers", text="Инженеры (Приборы)")
        self.tree.heading("rejects", text="Отказы (Д1ОО5)")

        self.tree.column("time", width=60, anchor="center")
        self.tree.column("event", width=300, anchor="w")
        self.tree.column("queue", width=150, anchor="center")
        self.tree.column("package", width=150, anchor="center")
        self.tree.column("engineers", width=200, anchor="center")
        self.tree.column("rejects", width=100, anchor="center")

        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        
        scrollbar = ttk.Scrollbar(root, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.reset_model()

    def reset_model(self):
        # Сброс и создание новой модели
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Параметры для симуляции: 2 инженера, очередь на 3 места
        self.model = SimulationModel(num_engineers=2, queue_capacity=3, arrival_mean=2.0)
        
        # Логируем стартовое состояние
        self.model.log_event("Моделирование начато")

    def make_step(self):
        # Делаем один шаг в модели
        success = self.model.step()
        if not success:
            self.tree.insert("", "end", values=("---", "Моделирование завершено", "", "", "", ""))
            return

        # Обновляем таблицу (берем последнюю запись из лога)
        last_log = self.model.calendar_log[-1]
        self.tree.insert("", "end", values=last_log)
        
        # Авто-прокрутка вниз
        self.tree.yview_moveto(1.0)


if __name__ == "__main__":
    root = tk.Tk()
    app = SimulationApp(root)
    root.mainloop()
