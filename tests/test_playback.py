"""Playback controller and interactive transport controls."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QPoint, QRect, Qt, QTimer
from PySide6.QtWidgets import QApplication, QScrollArea

from algorithms import ALGORITHMS
from gui.dashboard import DEFAULT_QUEUE, MainWindow
from gui.playback import PlaybackController
from main import configure_ui_font


class PlaybackControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.application = QApplication.instance() or QApplication([])
        cls.application.setQuitOnLastWindowClosed(False)
        configure_ui_font(cls.application)

    @classmethod
    def setUpClass(cls) -> None:
        cls.application = QApplication.instance() or QApplication([])

    def _wait_for_events(self, milliseconds: int) -> None:
        loop = QEventLoop()
        QTimer.singleShot(milliseconds, loop.quit)
        loop.exec()

    def test_next_previous_and_reset_preserve_movement_totals(self) -> None:
        controller = PlaybackController()
        result = ALGORITHMS["FCFS"]([10, 20], 5, 30)
        controller.load_result(result)

        controller.next_step()
        self.assertEqual(controller.completed_steps, 1)
        self.assertEqual(controller.current_head, 10)
        self.assertEqual(controller.total_movement_so_far, 5)

        controller.previous_step()
        self.assertEqual(controller.completed_steps, 0)
        self.assertEqual(controller.current_head, 5)
        self.assertEqual(controller.total_movement_so_far, 0)

        controller.next_step()
        controller.next_step()
        self.assertEqual(controller.state, "complete")
        self.assertEqual(controller.current_head, 20)
        self.assertEqual(
            controller.total_movement_so_far, result.total_head_movement
        )
        controller.previous_step()
        self.assertEqual(controller.completed_steps, 1)
        controller.reset()
        self.assertEqual(controller.state, "ready")
        self.assertEqual(controller.completed_steps, 0)
        self.assertEqual(controller.progress, 0.0)
        self.assertFalse(controller.timer_active)

    def test_all_scheduling_traces_can_be_stepped_to_completion(self) -> None:
        for name, algorithm in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = algorithm([32, 12, 45, 12], 25, 60, "left")
                controller = PlaybackController()
                controller.load_result(result)
                while controller.completed_steps < len(result.movements):
                    controller.next_step()
                self.assertEqual(controller.state, "complete")
                self.assertEqual(controller.current_head, result.physical_path[-1])
                self.assertEqual(
                    controller.total_movement_so_far,
                    result.total_head_movement,
                )

    def test_timer_pause_resume_speed_and_event_loop_responsiveness(self) -> None:
        controller = PlaybackController()
        controller.load_result(ALGORITHMS["FCFS"]([100], 0, 200))
        timer = controller.timer

        controller.play()
        controller.play()
        self.assertTrue(controller.timer_active)
        self.assertEqual(controller.state, "playing")
        self.assertEqual(controller.findChildren(QTimer), [timer])
        self._wait_for_events(150)
        progress_before_pause = controller.progress
        self.assertGreater(progress_before_pause, 0)

        heartbeat: list[bool] = []
        QTimer.singleShot(20, lambda: heartbeat.append(True))
        controller.pause()
        self.assertFalse(controller.timer_active)
        self.assertEqual(controller.state, "paused")
        paused_progress = controller.progress
        self._wait_for_events(45)
        self.assertEqual(controller.progress, paused_progress)
        self.assertTrue(heartbeat)

        controller.set_speed(0.5)
        self.assertEqual(controller.speed, 0.5)
        controller.resume()
        self.assertTrue(controller.timer_active)
        self._wait_for_events(100)
        slow_progress = (
            controller.completed_steps + controller.progress
        )
        controller.pause()

        controller.set_speed(4.0)
        self.assertEqual(controller.speed, 4.0)
        controller.resume()
        self._wait_for_events(70)
        fast_progress = controller.completed_steps + controller.progress
        self.assertGreater(fast_progress, slow_progress)
        self.assertIs(controller.timer, timer)

        controller.reset()
        self.assertEqual(controller.current_head, 0)
        self.assertEqual(controller.total_movement_so_far, 0)
        self.assertFalse(controller.timer_active)


class PlaybackUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.application = QApplication.instance() or QApplication([])
        configure_ui_font(cls.application)

    def setUp(self) -> None:
        self.window = MainWindow()
        self.window.show()
        self.application.processEvents()
        self.window.run_simulation()

    def tearDown(self) -> None:
        self.window.simulator_page.playback.reset()
        self.window.close()

    def _wait_for_events(self, milliseconds: int) -> None:
        loop = QEventLoop()
        QTimer.singleShot(milliseconds, loop.quit)
        loop.exec()

    def test_every_transport_button_and_speed_selector(self) -> None:
        page = self.window.simulation_page
        controller = page.playback
        self.assertIs(self.window.pages.currentWidget(), page)

        page.play_button.click()
        self.assertEqual(controller.state, "playing")
        self.assertTrue(controller.timer_active)
        heartbeat: list[bool] = []
        QTimer.singleShot(40, lambda: heartbeat.append(True))
        for _ in range(50):
            if controller.current_head > 53:
                break
            self._wait_for_events(20)
        self.assertTrue(heartbeat)
        self.assertGreater(controller.current_head, 53)
        self.assertTrue(page.movement_chart._active_path.get_segments())

        page.pause_button.click()
        self.assertEqual(controller.state, "paused")
        self.assertFalse(controller.timer_active)

        page.resume_button.click()
        self.assertEqual(controller.state, "playing")
        self.assertTrue(controller.timer_active)

        page.next_step_button.click()
        self.assertEqual(controller.completed_steps, 1)
        self.assertEqual(controller.state, "paused")
        self.assertTrue(page.movement_chart._path.get_segments())
        self.assertEqual(len(page.movement_chart._visited.get_offsets()), 1)
        self.assertEqual(page.trace_table.currentRow(), 0)
        self.assertEqual(page.trace_table.item(0, 1).text(), "53")
        self.assertEqual(page.trace_table.item(0, 2).text(), "98")
        self.assertEqual(page.stats["current_head"].value.text(), "98.0")
        self.assertEqual(page.stats["total_movement"].value.text(), "45.0")
        self.assertEqual(page.stats["completed_requests"].value.text(), "1")
        self.assertEqual(page.stats["remaining_requests"].value.text(), "7")
        self.assertIn("FCFS", page.trace_table.item(0, 4).text())
        self.assertEqual(len(page.movement_chart._direction_arrows), 1)
        self.assertEqual(len(page.movement_chart._requested.get_offsets()), 7)

        page.previous_step_button.click()
        self.assertEqual(controller.completed_steps, 0)
        self.assertEqual(controller.state, "ready")
        self.assertEqual(page.stats["current_head"].value.text(), "53.0")
        self.assertEqual(page.stats["completed_requests"].value.text(), "0")

        for index, speed in enumerate(PlaybackController.SPEEDS):
            page.speed_input.setCurrentIndex(index)
            self.assertEqual(controller.speed, speed)

        page.play_button.click()
        self.assertEqual(controller.state, "playing")
        page.reset_button.click()
        self.assertEqual(controller.state, "ready")
        self.assertEqual(controller.completed_steps, 0)
        self.assertFalse(controller.timer_active)
        self.assertFalse(page.movement_chart._path.get_segments())
        page.back_button.click()
        config = self.window.simulator_page
        config.reset_button.click()
        self.assertEqual(config.queue_input.text(), DEFAULT_QUEUE)
        self.assertIsNone(page.result)
        self.assertEqual(controller.state, "idle")

    def test_queue_validation_appears_inline_and_clears_after_run(self) -> None:
        simulation_page = self.window.simulation_page
        simulation_page.back_button.click()
        config = self.window.simulator_page
        config.queue_input.setText("12,,24")
        config.run_button.click()
        self.assertTrue(config.error_label.isVisible())
        self.assertIn("empty entries", config.error_label.text())

        config.queue_input.setText("12, 24")
        config.run_button.click()
        self.assertFalse(config.error_label.isVisible())
        if simulation_page.result is None:
            self.fail("A valid request queue did not produce a result.")
        self.assertIs(self.window.pages.currentWidget(), simulation_page)
        self.assertEqual(simulation_page.result.seek_sequence, (12, 24))

    def test_boundary_and_circular_steps_do_not_count_as_serviced_requests(self) -> None:
        page = self.window.simulation_page
        config = self.window.simulator_page
        page.back_button.click()
        config.queue_input.setText("80, 20")
        config.head_input.setValue(50)
        config.cylinders_input.setValue(100)
        config.direction_input.setCurrentIndex(0)
        config.algorithm_input.setCurrentText("C-SCAN")
        config.run_button.click()

        page.next_step_button.click()
        self.assertEqual(page.stats["completed_requests"].value.text(), "1")
        self.assertEqual(page.stats["remaining_requests"].value.text(), "1")
        self.assertEqual(page.trace_table.currentRow(), 0)
        self.assertEqual(len(page.movement_chart._visited.get_offsets()), 1)

        page.next_step_button.click()
        self.assertEqual(page.stats["current_head"].value.text(), "99.0")
        self.assertEqual(page.stats["total_movement"].value.text(), "49.0")
        self.assertEqual(page.stats["completed_requests"].value.text(), "1")
        self.assertEqual(page.stats["remaining_requests"].value.text(), "1")
        self.assertEqual(page.trace_table.currentRow(), 1)
        self.assertIn("boundary", page.explanation_label.text())
        self.assertEqual(len(page.movement_chart._direction_arrows), 2)

        page.next_step_button.click()
        self.assertEqual(page.stats["current_head"].value.text(), "0.0")
        self.assertEqual(page.stats["completed_requests"].value.text(), "1")
        self.assertEqual(len(page.movement_chart._requested.get_offsets()), 1)
        self.assertEqual(len(page.movement_chart._direction_arrows), 3)

        page.next_step_button.click()
        self.assertEqual(page.stats["completed_requests"].value.text(), "2")
        self.assertEqual(page.stats["remaining_requests"].value.text(), "0")

    def test_simulation_navigation_preserves_configuration(self) -> None:
        page = self.window.simulation_page
        config = self.window.simulator_page
        page.back_button.click()
        config.queue_input.setText("12, 24, 31")
        config.head_input.setValue(28)
        config.cylinders_input.setValue(90)
        config.direction_input.setCurrentIndex(1)
        config.algorithm_input.setCurrentText("LOOK")

        config.run_button.click()
        self.application.processEvents()
        self.assertIs(self.window.pages.currentWidget(), page)
        self.assertEqual(page.result.algorithm_name, "LOOK")
        self.assertEqual(page.algorithm_badge.text(), "LOOK")
        self.assertEqual(page.request_queue_text, "12, 24, 31")
        self.assertEqual(page.configuration_values["initial_head"].text(), "28")
        self.assertEqual(page.configuration_values["cylinders"].text(), "90")
        self.assertEqual(page.configuration_values["direction"].text(), "Left")

        page.back_button.click()
        self.application.processEvents()
        self.assertIs(
            self.window.pages.currentWidget().widget(),
            config,
        )
        self.assertEqual(config.queue_input.text(), "12, 24, 31")
        self.assertEqual(config.head_input.value(), 28)
        self.assertEqual(config.cylinders_input.value(), 90)
        self.assertEqual(config.direction_input.currentData(), "left")
        self.assertEqual(config.algorithm_input.currentText(), "LOOK")

    def test_request_list_add_remove_clear_and_explicit_recalculation(self) -> None:
        page = self.window.simulation_page
        active_result = page.result
        if active_result is None:
            self.fail("The setup simulation did not produce an active result.")

        page.add_request_input.setValue(42)
        page.add_request_button.click()
        self.assertEqual(page.request_list.count(), 9)
        self.assertTrue(page.request_queue_text.endswith(", 42"))
        self.assertIs(page.result, active_result)

        page.request_list.setCurrentRow(0)
        page.remove_request_button.click()
        self.assertEqual(page.request_list.count(), 8)
        self.assertEqual(
            page.request_list.item(0).data(Qt.ItemDataRole.UserRole), 183
        )
        self.assertIs(page.result, active_result)

        page.clear_requests_button.click()
        self.assertEqual(page.request_list.count(), 0)
        self.assertEqual(page.request_queue_text, "")
        self.assertIs(page.result, active_result)

        page.add_request_input.setValue(23)
        page.add_request_button.click()
        page.run_button.click()
        self.assertEqual(page.result.seek_sequence, (23,))
        self.assertEqual(self.window.simulator_page.queue_input.text(), "23")

    def test_staged_configuration_is_preserved_when_returning_to_configuration(
        self,
    ) -> None:
        page = self.window.simulation_page
        config = self.window.simulator_page
        page.head_input.setValue(70)
        page.cylinders_input.setValue(240)
        page.direction_input.setCurrentIndex(1)
        page.algorithm_input.setCurrentText("LOOK")
        page.add_request_input.setValue(15)
        page.add_request_button.click()

        page.back_button.click()

        self.assertEqual(config.queue_input.text(), f"{DEFAULT_QUEUE}, 15")
        self.assertEqual(config.head_input.value(), 70)
        self.assertEqual(config.cylinders_input.value(), 240)
        self.assertEqual(config.direction_input.currentData(), "left")
        self.assertEqual(config.algorithm_input.currentText(), "LOOK")

    def test_invalid_staged_configuration_keeps_active_result_unchanged(self) -> None:
        page = self.window.simulation_page
        config = self.window.simulator_page
        active_result = page.result

        page.cylinders_input.setValue(100)
        page.run_button.click()

        self.assertIs(page.result, active_result)
        self.assertIs(page.playback.result, active_result)
        self.assertFalse(config.error_label.isHidden())
        self.assertIn("Request cylinders", config.error_label.text())
    def test_all_algorithms_load_on_the_simulation_page(self) -> None:
        config = self.window.simulator_page
        page = self.window.simulation_page
        for name in ALGORITHMS:
            with self.subTest(algorithm=name):
                if self.window.pages.currentWidget() is page:
                    page.back_button.click()
                config.algorithm_input.setCurrentText(name)
                config.run_button.click()
                self.assertIs(self.window.pages.currentWidget(), page)
                self.assertIsNotNone(page.result)
                self.assertEqual(page.result.algorithm_name, name)
                self.assertEqual(page.algorithm_badge.text(), name)
                self.assertEqual(len(self.window.comparison_page.chart.figure.axes), 1)

    def test_simulation_controls_fit_at_desktop_resolution(self) -> None:
        self.window.resize(1366, 768)
        self.application.processEvents()
        page = self.window.simulation_page

        self.assertIs(self.window.pages.currentWidget(), page)
        self.assertNotIsInstance(self.window.pages.currentWidget(), QScrollArea)

        splitter_sizes = page.column_splitter.sizes()
        self.assertEqual(len(splitter_sizes), 2)
        self.assertGreater(splitter_sizes[0], 0)
        self.assertGreater(splitter_sizes[1], 0)
        self.assertTrue(page.left_scroll.isHidden())

        right_controls = (
            page.stats["total_movement"],
            page.stats["request_count"],
            page.stats["average_movement"],
            page.stats["current_head"],
            page.live_status_summary,
            page.sequence_text,
            page.trace_table,
            page.algorithm_description,
        )

        center_controls = (
            page.movement_chart,
            page.play_button,
            page.pause_button,
            page.resume_button,
            page.previous_step_button,
            page.next_step_button,
            page.reset_button,
            page.speed_input,
        )

        for widget in right_controls:
            with self.subTest(panel="results", widget=type(widget).__name__):
                position = widget.mapTo(page.right_scroll.viewport(), QPoint(0, 0))
                bounds = QRect(position, widget.size())
                self.assertTrue(
                    page.right_scroll.viewport().rect().contains(bounds),
                    f"{type(widget).__name__} is clipped in the results panel.",
                )

        for widget in center_controls:
            with self.subTest(panel="center", widget=type(widget).__name__):
                position = widget.mapTo(page.center_panel, QPoint(0, 0))
                bounds = QRect(position, widget.size())
                self.assertTrue(
                    page.center_panel.rect().contains(bounds),
                    f"{type(widget).__name__} extends beyond the live panel.",
                )

        self.window.resize(1080, 720)
        self.application.processEvents()
        self.assertGreaterEqual(page.center_panel.width(), 310)
        self.assertGreater(page.right_scroll.viewport().width(), 0)
        self.assertGreaterEqual(page.movement_chart.width(), 300)




