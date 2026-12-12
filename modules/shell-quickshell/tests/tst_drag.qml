import QtQuick
import QtTest
import "../config/quickshell/hyprland-desktop"

Item {
    width: 300
    height: 100

    WidgetSlider {
        id: slider
        width: 240
        sourceValue: 0.1
        onMoved: {
            test.moves++;
            sourceValue = value;
        }
    }

    TestCase {
        id: test
        name: "WidgetDrag"
        property int moves: 0
        when: windowShown

        function test_drag() {
            verify(slider.height >= 28);
            mousePress(slider, 33, 4);
            mouseMove(slider, 145, 5, 20);
            verify(slider.value > 0.5);
            // Simulate an out-of-date volume update while dragging.
            slider.sourceValue = 0.05;
            wait(30);
            verify(slider.value > 0.5);
            mouseMove(slider, 220, 15, 20);
            mouseRelease(slider, 220, 15);
            wait(220);
            verify(slider.value > 0.88);
            verify(moves >= 2);
            slider.sourceValue = 0.25;
            tryCompare(slider, "value", 0.25);
        }
    }
}
