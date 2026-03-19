from manim import *

class CircleVideo(Scene):
    def construct(self):
        title = Text("Circle").to_edge(UP)
        circle = Circle(radius=2, color=BLUE).set_stroke(width=8)
        circle.set_fill(BLUE, opacity=0.25)
        center = Dot(ORIGIN)
        radius_line = Line(ORIGIN, RIGHT*2, color=YELLOW)

        self.play(Write(title))
        self.play(Create(circle), run_time=2)
        self.play(FadeIn(center), run_time=0.6)
        self.play(GrowFromCenter(radius_line))
        self.play(Rotate(radius_line, angle=TAU, about_point=ORIGIN), run_time=3, rate_func=linear)
        self.play(FadeOut(radius_line), FadeOut(center))
        self.play(circle.animate.set_fill(BLUE, opacity=0.6), run_time=1)
        self.wait(0.5)
        self.play(circle.animate.set_stroke(RED, width=8), run_time=1)
        self.wait(0.5)
