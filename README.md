# McChess-Roomate-Elo
Chess Elo ranking for me and my 4 roommates on McDade street -> McChess Elo. Using preexisting Elo formula formerly used by Chess.com with a slightly modified K-factor, and a series of function to make it compatible in a shared Google drive so that each of the 5 of us can log games easily using Colab.

# Elo Formula
From Chess.com, or from Arpad Elo: 
1.0 / (1.0 + 10 ** ((r_opp - r_self) / 400.0))
Creates and expected result between (0,1) based on the difference in Elo

Change in Elo, again this is not my work but the same as Chess.com:
New = r_self + k_factor(games_played) * (score - expected_score(r_self, r_opp))
This updated the Elo based on the k-factor (explanation to come) and the result compared to the expected result. Elo will change more drastically for a larger difference in Elo, but total points are conserved. 

# K - Factor for few players, few games
As we are only 5 and will take a while to log an incredible amount of games, I set the K-factor to start at 40 for 10 games and then go down to 30 after that point is reached for each player. A standard K-factor is 20, but 40 is generally used for newer/unranked players, and at the Grandmaster level a common K-factor is 10. I thought this would give us more variability and make the changes in Elo more drastic and fun.

# Accessibility
With the help of Claude, I made a bunch of functions to add games, change results, delete games, see results, and create a graph showing how ratings have changed over time. I wanted to ensure that we would all be able to use a shared Google folder with the names.csv, games.csv, and a colab file to add games that would immediately be added to the games.csv. 
