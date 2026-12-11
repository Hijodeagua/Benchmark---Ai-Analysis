# Which AI model is best? Often the test cannot say

*Tremayne Watterson, 11 December 2026*

AI models are compared by giving them the same test and ranking the scores. One widely used test, GPQA Diamond, has 198 hard science questions. The chart shows the top of the ranking for 349 model versions tested by Epoch AI, a research organization.

![Figure 4](figures/fig4_ranked_dots.png)

Each dot is the best estimate of the share of questions a model gets right. Each bar shows where its true score probably lies. The bars are wide, and they overlap.

**The top 17 are too close to call.** One model is first on paper. For each of the next 16, also in blue, the chance that the leader is really the better model is below 90%. With different questions, the order among them could easily change. Only the gray models are probably behind.

Scores are uncertain for two reasons. First, a test is a sample: 198 questions are a small slice of what a model could be asked, and a model can be lucky in the ones it gets. Second, these models do not answer the same way every time. Repeat the test and a typical model's score moves by about 2 points.

Among these top models, two scores need to be about 2.4 points apart before the higher one is 90% likely to belong to the better model. The top 15 scores sit within 2.5 points. Shorter tests need bigger gaps: for a model that gets 80% right and is tested once, about 10.8 points on a test of 45 questions, against 2.0 on a test of 1,324.

So when a new model takes first place by a point, on a test this size, read it as a tie. A lead means more when the gap is large or the test is long.

Data: Epoch AI, CC BY. Full analysis: writeup.md.
