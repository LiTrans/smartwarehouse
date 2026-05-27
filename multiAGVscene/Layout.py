import copy
import random
import sys
import os
import math
import csv
from collections import namedtuple
from operator import itemgetter
sys.path.append(os.path.dirname(__file__))

class Layout:
    """"This class is used to create the layout of the multiAGV scene
    1.create layout
    2.create task
    3.manage layout information
    """
    def __init__(self, storage_station_x_width=3, storage_station_y_width=2, storage_station_x_num=2,
                 storage_station_y_num=2, picking_station_number=2, layout_list=None, task_list=None):
        """--------------create layout--------------"""
        if layout_list is None:
            """storage station location"""
            self.storage_station_x_width = storage_station_x_width  # island size
            self.storage_station_y_width = storage_station_y_width  # island size
            self.storage_station_interval = 1  # island interval
            self.storage_station_bottom = 2
            self.storage_station_x_num = storage_station_x_num  # island number
            self.storage_station_y_num = storage_station_y_num  # island number
            self.storage_station_list = self.__create_storage_station()  # 从1开始计数

            """size of scene"""
            self.scene_x_width = self.storage_station_x_num*(self.storage_station_x_width+self.storage_station_interval)+self.storage_station_interval
            self.scene_y_width = self.storage_station_y_num*(self.storage_station_y_width+self.storage_station_interval)+self.storage_station_interval+self.storage_station_bottom

            """picking station location"""
            self.picking_station_number = picking_station_number
            self.picking_station_list = self.__create_picking_station()
        else:
            """create storage station, picking station location by list"""
            self.storage_station_list, self.picking_station_list = self.__create_ss_ps_by_list(layout_list)
            """size of scene"""
            self.scene_x_width = len(layout_list[0])
            self.scene_y_width = len(layout_list)
        self.layout, self.layout_original = [], []

        """--------------create task--------------"""
        self.task_list = None
        self.task_is_fixed = True
        if task_list is None:
            self.task_is_fixed = False
        else:
            self.task_list = task_list
            self.task_is_fixed = True
        self.task_arrangement = [[], [], []]  # record task arrangement: [[order1, order2], [veh1, vhe2], [0, 1]]
        self.task_finished = False
        self.task_list_len_init = 0 ### initial number of tasks, before veh begin to move
        self.task_next_add_time = 0
        self.task_from_file = False
        self.task_list_from_file = [] ### referenced task list. use parameters in this list to create tasks
        self.task_list_begin_pos = 0 ### begin position from file

        self.init()

    def init(self):
        """create task"""
        if not self.task_is_fixed:
            self.task_list, self.task_list_len_init = self.__create_task()
        self.task_finished = False
        self.task_arrangement = [[], [], []]  # [order], [veh], [stage]
        """"layout in matrix"""
        self.layout = self.__create_layout()
        self.layout_original = copy.deepcopy(self.layout)

    def __create_ss_ps_by_list(self, layout_list):
        picking_station_class = namedtuple('ps', 'x_position y_position')
        picking_station_list = []

        storage_station_class = namedtuple('ss', 'x_position y_position')
        storage_station_list = []
        for y in range(len(layout_list)):
            for x in range(len(layout_list[0])):
                if layout_list[y][x] == 0:
                    pass
                elif layout_list[y][x] == 1:  # storage station
                    storage_station_list.append(storage_station_class(x+1, y+1))
                elif layout_list[y][x] == 2:  # picking station
                    picking_station_list.append(picking_station_class(x+1, y+1))

        return storage_station_list, picking_station_list

    def __create_picking_station(self):
        picking_station_class = namedtuple('ps', 'x_position y_position')
        picking_station_list = []
        for i in range(self.picking_station_number):
            x_position = int(self.scene_x_width*(i+1)/(self.picking_station_number+1)+1)
            y_position = self.scene_y_width-1
            picking_station_list.append(picking_station_class(x_position, y_position))
        return picking_station_list

    def __create_storage_station(self):
        storage_station_class = namedtuple('ss', 'x_position y_position')
        storage_station_list = []
        for y_num in range(self.storage_station_y_num):
            for y_width in range(self.storage_station_y_width):
                y_position = y_num*(self.storage_station_y_width+self.storage_station_interval)+y_width+1+1
                for x_num in range(self.storage_station_x_num):
                    for x_width in range(self.storage_station_x_width):
                        x_position = x_num*(self.storage_station_x_width+self.storage_station_interval)+x_width+1+1
                        storage_station_list.append(storage_station_class(x_position, y_position))
        return storage_station_list

    ### original code, generate tasks randomly distributed in storage_station area
    # def __create_task(self):
    def __create_task_random(self):
        task_list = []
        ss_list = copy.deepcopy(self.storage_station_list)
        ps_list = copy.deepcopy(self.picking_station_list)
        # task_list_len = random.randint(int(len(ss_list)/2), len(ss_list))
        task_list_len = random.randint(int(len(ss_list)/4), int(len(ss_list)/2)) ### init number of tasks
        task_list_init_len = task_list_len
        while True:
            task_priority = []
            task_deadline = []
            task_cost = []
            task_addtime = []
            task_picktime = []
            task_finishtime = []
            i = random.randint(0, len(ss_list)-1)
            j = random.randint(0, len(ps_list)-1)
            start_location = ss_list.pop(i)
            target_location = ps_list[j]
            k = random.randint(1, 100)  ### added parameter. priority and deadline. 4 priorities. 1=highest priority, 4=lowest priority.
            if k <= 10:
                task_priority.append(1)
            elif k <= 30:
                task_priority.append(2)
            elif k <= 60:
                task_priority.append(3)
            else:
                task_priority.append(4)
            task_deadline.append(0)
            task_cost.append(0) ### linked to task priority
            task_addtime.append(0) ### initially all three times are 0
            task_picktime.append(0)
            task_finishtime.append(0)
            task_list.append(start_location + target_location + tuple(task_priority) + tuple(task_deadline) +
                             tuple(task_cost) + tuple(task_addtime) + tuple(task_picktime) + tuple(task_finishtime))
            task_list_len -= 1
            # if len(ss_list) == 0:
            if task_list_len == 0:
                break
        return task_list, task_list_init_len

    ### added function. generate tasks by defined excel file. if file not exist generate tasks randomly
    def __create_task(self):
        task_list = []
        task_begin_number = self.task_list_begin_pos
        storage_station_len = len(self.storage_station_list)
        picking_station_len = len(self.picking_station_list)
        task_filepath = os.path.join(os.path.split(os.path.abspath(__file__))[0], "e-commerce-shipping-data.csv")
        if os.path.exists(task_filepath):  ### file exist ### ### ONLY APPLY TO ss_y_num=5!!!! IN OTHER CASE CODE MUST BE ADJUSTED!!!!
            with open(task_filepath, "r", encoding='utf-8') as csvfile:
                reader = csv.reader(csvfile, dialect='excel')
                self.task_list_from_file = list(reader)
            task_list_len = random.randint(int(storage_station_len/4), int(storage_station_len/2)) ### init number of tasks
            while True:
                task_priority = []
                task_deadline = []
                task_cost = []
                task_addtime = []
                task_picktime = []
                task_finishtime = []
                match self.task_list_from_file[task_begin_number][1]: ### location in storage_station for the task
                    case 'A': ### farest storage station zone from picking station. y_pos in (0, storage_station_y_width]
                        while True:
                            i = random.randint(0, storage_station_len - 1)
                            loc_x, loc_y = self.storage_station_list[i]
                            if 0 < loc_y <= self.storage_station_y_width:
                                break
                    case 'B': ### y_pos in (storage_station_y_width + storage_station_interval, (storage_station_y_width + storage_station_interval) + storage_station_y_width]
                        while True:
                            i = random.randint(0, storage_station_len - 1)
                            loc_x, loc_y = self.storage_station_list[i]
                            if (self.storage_station_y_width + self.storage_station_interval) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) + self.storage_station_y_width):
                                break
                    case 'C': ### y_pos in ((storage_station_y_width + storage_station_interval) * 2, (storage_station_y_width + storage_station_interval) * 2 + storage_station_y_width]
                        while True:
                            i = random.randint(0, storage_station_len - 1)
                            loc_x, loc_y = self.storage_station_list[i]
                            if ((self.storage_station_y_width + self.storage_station_interval) * 2) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) * 2 + self.storage_station_y_width):
                                break
                    case 'D': ### y_pos in ((storage_station_y_width + storage_station_interval) * 3, (storage_station_y_width + storage_station_interval) * 3 + storage_station_y_width]
                        while True:
                            i = random.randint(0, storage_station_len - 1)
                            loc_x, loc_y = self.storage_station_list[i]
                            if ((self.storage_station_y_width + self.storage_station_interval) * 3) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) * 3 + self.storage_station_y_width):
                                break
                    case 'F': ### nearest storage station zone from picking station. y_pos in ((storage_station_y_width + storage_station_interval) * 4, (storage_station_y_width + storage_station_interval) * 4 + storage_station_y_width]
                        while True:
                            i = random.randint(0, storage_station_len - 1)
                            loc_x, loc_y = self.storage_station_list[i]
                            if ((self.storage_station_y_width + self.storage_station_interval) * 4) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) * 4 + self.storage_station_y_width):
                                break
                j = random.randint(0, picking_station_len - 1)
                start_location = self.storage_station_list[i]
                target_location = self.picking_station_list[j]
                match self.task_list_from_file[task_begin_number][4]:
                    case '1':
                        task_priority.append(1)
                    case '2':
                        task_priority.append(2)
                    case '3':
                        task_priority.append(3)
                    case '4':
                        task_priority.append(4)
                    case '5':
                        task_priority.append(4)
                task_deadline.append(0)
                task_cost.append(0)
                task_addtime.append(0) ### initially all three times are 0
                task_picktime.append(0)
                task_finishtime.append(0)
                task_list.append(start_location + target_location + tuple(task_priority) + tuple(task_deadline) +
                                 tuple(task_cost) + tuple(task_addtime) + tuple(task_picktime) + tuple(task_finishtime))
                task_begin_number += 1
                task_list_len -= 1
                if task_list_len == 0:
                    break
            task_list_init_len = len(task_list)
            self.task_from_file = True
            return task_list, task_list_init_len
        else: ### file not exist. generate tasks randomly
            return self.__create_task_random()

    def __create_layout(self):
        # 0:track, 1:occupied ss, 2:empty ss. 3:ps
        line = []
        layout = []
        for j in range(self.scene_y_width):
            for i in range(self.scene_x_width):
                block_value = 0
                if (i+1, j+1) in self.storage_station_list:
                    block_value = 1
                if (i+1, j+1) in self.picking_station_list:
                    block_value = 2
                line.append(block_value)
            layout.append(line)
            line = []
        return layout

    def change_layout(self, x_dim, y_dim, value):
        self.layout[y_dim][x_dim] = value

    def add_task(self, task_list, running_time):
        if self.task_from_file:
            task_priority = []
            task_deadline = []
            task_cost = []
            task_addtime = []
            task_picktime = []
            task_finishtime = []
            task_begin_number = len(task_list)
            storage_station_len = len(self.storage_station_list)
            picking_station_len = len(self.picking_station_list)
            match self.task_list_from_file[task_begin_number][1]:  ### location in storage_station for the task
                case 'A':  ### farest storage station zone from picking station. y_pos in (0, storage_station_y_width]
                    while True:
                        i = random.randint(0, storage_station_len - 1)
                        loc_x, loc_y = self.storage_station_list[i]
                        if 0 < loc_y <= self.storage_station_y_width:
                            break
                case 'B':  ### y_pos in (storage_station_y_width + storage_station_interval, (storage_station_y_width + storage_station_interval) + storage_station_y_width]
                    while True:
                        i = random.randint(0, storage_station_len - 1)
                        loc_x, loc_y = self.storage_station_list[i]
                        if (self.storage_station_y_width + self.storage_station_interval) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) + self.storage_station_y_width):
                            break
                case 'C':  ### y_pos in ((storage_station_y_width + storage_station_interval) * 2, (storage_station_y_width + storage_station_interval) * 2 + storage_station_y_width]
                    while True:
                        i = random.randint(0, storage_station_len - 1)
                        loc_x, loc_y = self.storage_station_list[i]
                        if ((self.storage_station_y_width + self.storage_station_interval) * 2) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) * 2 + self.storage_station_y_width):
                            break
                case 'D':  ### y_pos in ((storage_station_y_width + storage_station_interval) * 3, (storage_station_y_width + storage_station_interval) * 3 + storage_station_y_width]
                    while True:
                        i = random.randint(0, storage_station_len - 1)
                        loc_x, loc_y = self.storage_station_list[i]
                        if ((self.storage_station_y_width + self.storage_station_interval) * 3) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) * 3 + self.storage_station_y_width):
                            break
                case 'F':  ### nearest storage station zone from picking station. y_pos in ((storage_station_y_width + storage_station_interval) * 4, (storage_station_y_width + storage_station_interval) * 4 + storage_station_y_width]
                    while True:
                        i = random.randint(0, storage_station_len - 1)
                        loc_x, loc_y = self.storage_station_list[i]
                        if ((self.storage_station_y_width + self.storage_station_interval) * 4) < loc_y <= ((self.storage_station_y_width + self.storage_station_interval) * 4 + self.storage_station_y_width):
                            break
            j = random.randint(0, picking_station_len - 1)
            start_location = self.storage_station_list[i]
            target_location = self.picking_station_list[j]
            match self.task_list_from_file[task_begin_number][4]:
                case '1':
                    task_priority.append(1)
                    task_deadline.append(running_time + random.randint(0, 30))
                case '2':
                    task_priority.append(2)
                    task_deadline.append(running_time + random.randint(30, 60))
                case '3':
                    task_priority.append(3)
                    task_deadline.append(running_time + random.randint(60, 600))
                case '4':
                    task_priority.append(4)
                    task_deadline.append(running_time + random.randint(60, 1200))
                case '5':
                    task_priority.append(4)
                    task_deadline.append(running_time + random.randint(60, 1200)) ### since 2 task_priority in file correspond to 1 task_priority in code
            task_cost.append(0)
            task_addtime.append(running_time) ### task_addtime is current time
            task_picktime.append(0)
            task_finishtime.append(0)
            task_list.append(start_location + target_location + tuple(task_priority) + tuple(task_deadline) +
                             tuple(task_cost) + tuple(task_addtime) + tuple(task_picktime) + tuple(task_finishtime))
            return task_list
        else:
            task_priority = []
            task_deadline = []
            task_cost = []
            task_addtime = []
            task_picktime = []
            task_finishtime = []
            ss_list = copy.deepcopy(self.storage_station_list)
            ps_list = copy.deepcopy(self.picking_station_list)
            i = random.randint(0, len(ss_list) - 1)
            j = random.randint(0, len(ps_list) - 1)
            start_location = ss_list[i]
            target_location = ps_list[j]
            k = random.randint(1, 100) ### added parameter. priority and deadline. 4 priorities. 1=highest priority, 4=lowest priority.
            if k <= 10:
                task_priority.append(1)
                task_deadline.append(running_time + random.randint(0, 30))
            elif k <= 30:
                task_priority.append(2)
                task_deadline.append(running_time + random.randint(30, 60))
            elif k <= 60:
                task_priority.append(3)
                task_deadline.append(running_time + random.randint(60, 600))
            else:
                task_priority.append(4)
                task_deadline.append(running_time + random.randint(60, 1200))
            task_cost.append(0)  ### linked to task priority
            task_addtime.append(running_time) ### task_addtime is current time
            task_picktime.append(0)
            task_finishtime.append(0)
            task_list.append(start_location + target_location + tuple(task_priority) + tuple(task_deadline) +
                             tuple(task_cost) + tuple(task_addtime) + tuple(task_picktime) + tuple(task_finishtime))
            # task_list.append(start_location + target_location)
            return task_list

    def sort_task(self, task_list, task_arrangement):
        task_list_all = []
        task_list_tosort = []
        i = 0
        while i < len(task_arrangement[0]):
            task_list_all.append(task_list[i])
            i = i + 1
        i = len(task_arrangement[0])
        j = i
        while i < len(task_list):
            task_list_tosort.append(task_list[i])
            i = i + 1

        list.sort(task_list_tosort, key=itemgetter(4, 5)) ### sort according to task priority (4) then task deadline (5) ### if sort task OTHER THAN cost use this line
        #list.sort(task_list_tosort, key=itemgetter(6), reverse=True) ### (4, 5) ### sort according to task priority (4) then task deadline (5) ### if sort task by COST use this line

        i = len(task_arrangement[0])
        j = i
        while i < len(task_list):
            task_list_all.append(task_list_tosort[i - j])
            i = i + 1
        return task_list_all

    def calc_task_cost(self, task_list, task_finished, running_time):
        task_decay_rate_1 = 10 / 30 ### task cost decay rate for highest priority tasks
        task_decay_rate_2 = 6
        task_decay_rate_3 = (math.log(4, math.exp(1)) / 1440)
        task_decay_rate_4 = 2 / 1440 ### task cost decay rate for lowest priority tasks
        i = 0
        task_list_calc = list()
        task_list_new = []
        for task in task_list:
            task_l = list(copy.deepcopy(task))
            task_list_calc.append(task_l)
        for task in task_list_calc:
            i = i + 1
            if task[5] == 0: ### for initial task
                continue
            elif i < len(task_finished[2]):
                if task_finished[2][i] == 1: ### do not calc finished task costs
                    continue
                else:
                    match task[4]:
                        case 1: ### the highest priority task
                            if running_time > task[5]:
                                if running_time < task[5] + 30:
                                    task[6] = 4 + (running_time - task[5]) * task_decay_rate_1  ### task[6] - ((1 + task_decay_rate_1) ** math.sqrt(running_time - task[5])) ### high pri. task cost decay in power order
                                else:
                                    task[6] = 10
                            else:
                                task[6] = 0
                        case 2:
                            if running_time > task[5]:
                                if running_time < task[5] + 60:
                                    task[6] = 0 ### 4 + (running_time - task[5]) * task_decay_rate_1  ### task[6] - ((1 + task_decay_rate_1) ** math.sqrt(running_time - task[5])) ### high pri. task cost decay in power order
                                else:
                                    task[6] = task_decay_rate_2
                            else:
                                task[6] = 0
                        case 3:
                            if running_time > task[5]:
                                if running_time < task[5] + 1440:
                                    task[6] = math.exp((running_time - task[5]) * task_decay_rate_3)  ### task[6] - ((1 + task_decay_rate_1) ** math.sqrt(running_time - task[5])) ### high pri. task cost decay in power order
                                else:
                                    task[6] = 4
                            else:
                                task[6] = 0
                        case 4:
                            if running_time > task[5]:
                                if running_time < task[5] + 1440:
                                    task[6] = (running_time - task[5]) * task_decay_rate_4  ### task[6] - (task_decay_rate_4 * (running_time - task[5])) ### low pri. task cost decay linearly
                                else:
                                    task[6] = 2
                            else:
                                task[6] = 0
            else:
                match task[4]:
                    case 1: ### the highest priority task
                        if running_time > task[5]:
                            if running_time < task[5] + 30:
                                task[6] = 4 + (running_time - task[5]) * task_decay_rate_1  ### task[6] - ((1 + task_decay_rate_1) ** math.sqrt(running_time - task[5])) ### high pri. task cost decay in power order
                            else:
                                task[6] = 10
                        else:
                            task[6] = 0
                    case 2:
                        if running_time > task[5]:
                            if running_time < task[5] + 60:
                                task[6] = 0 ### 4 + (running_time - task[5]) * task_decay_rate_1  ### task[6] - ((1 + task_decay_rate_1) ** math.sqrt(running_time - task[5])) ### high pri. task cost decay in power order
                            else:
                                task[6] = task_decay_rate_2
                        else:
                            task[6] = 0
                    case 3:
                        if running_time > task[5]:
                            if running_time < task[5] + 1440:
                                task[6] = math.exp((running_time - task[5]) * task_decay_rate_3)  ### task[6] - ((1 + task_decay_rate_1) ** math.sqrt(running_time - task[5])) ### high pri. task cost decay in power order
                            else:
                                task[6] = 4
                        else:
                            task[6] = 0
                    case 4:
                        if running_time > task[5]:
                            if running_time < task[5] + 1440:
                                task[6] = (running_time - task[5]) * task_decay_rate_4  ### task[6] - (task_decay_rate_4 * (running_time - task[5])) ### low pri. task cost decay linearly
                            else:
                                task[6] = 2
                        else:
                            task[6] = 0
        for task in task_list_calc:
            task_n = tuple(copy.deepcopy(task))
            task_list_new.append(task_n)
        tuple(task_list_new)
        return task_list_new

    def calc_all_task_costs(self, task_list):
        task_cost = 0
        for task in task_list:
            task_cost = task_cost + task[6]
        return task_cost





